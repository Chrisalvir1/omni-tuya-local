from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
import time
from typing import Any

from homeassistant.exceptions import HomeAssistantError
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.helpers.event import async_track_time_interval

from .const import (
    BACKOFF_POLL_INTERVAL,
    CONF_DEVICE_ID,
    CONF_HOST,
    DEFAULT_DISCOVERY_INTERVAL,
    DEFAULT_POLL_INTERVAL,
    DOMAIN,
    MAX_POLL_FAILURES,
)
from .device import OmniTuyaDevice
from .dps import schema_from_dps
from .storage import TuyaDeviceStore
from .registry import device_for_entry

_LOGGER = logging.getLogger(__name__)

# Interval de poll reducido para alarm_kit — captura el trigger PIR efímero (DPS 106)
_ALARM_KIT_POLL_INTERVAL = 5  # segundos


class OmniTuyaLocalCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, store: TuyaDeviceStore) -> None:
        self.entry = entry
        self.store = store
        self.devices: dict[str, OmniTuyaDevice] = {}
        # Usamos set de ids para evitar callbacks duplicados (Bug #8)
        self._entity_refresh_callbacks: list[Any] = []
        self._registered_callback_ids: set[int] = set()
        self._udp_transports: list[Any] = []
        self._last_recovery_scan: float = 0.0
        self._recovery_scan_task: asyncio.Task | None = None
        self._lan_refresh_lock = asyncio.Lock()
        self._periodic_discovery_unsub = None
        self._state_tracker_unsub = None
        self._verification_tasks: dict[str, asyncio.Task] = {}
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(seconds=DEFAULT_POLL_INTERVAL),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        await self._ensure_devices()
        device_items = list(self.devices.items())
        if not device_items:
            return {
                "devices": self.store.all(),
                "dps": {},
                "available": {},
            }

        async def poll(device_id, device):
            result = await device.async_status()
            current = self.data
            if current is not None and self.devices.get(device_id) is device:
                if (current.get("dps", {}).get(device_id) != device.dps or
                        current.get("available", {}).get(device_id) != device.available):
                    self._publish_device_state(device_id, device)
            return result

        results = await asyncio.gather(
            *(poll(device_id, device) for device_id, device in device_items),
            return_exceptions=True,
        )

        dps_by_device: dict[str, dict[str, Any]] = {}
        availability: dict[str, bool] = {}
        dps_schema_changed = False

        for (device_id, device), result in zip(device_items, results):
            if isinstance(result, Exception):
                _LOGGER.error("Error inesperado en polling para %s: %s", device_id, result)
                dps_by_device[device_id] = device.dps
            elif not result and device.is_sleep_device:
                dps_by_device[device_id] = device.dps
            else:
                # Another command may have updated this device while gather
                # waited for a different device. Publish the current cache.
                dps_by_device[device_id] = device.dps

            # Persist only the shape observed on the LAN, not values.  This
            # lets entities remain visible after a restart even if a device is
            # temporarily offline, while avoiding unsafe guessed controls.
            config = self.store.get(device_id)
            detected_version = device.detected_protocol_version
            if (
                config
                and detected_version
                and str(config.get("version")) != detected_version
            ):
                updated = dict(config)
                updated["version"] = detected_version
                await self.store.add(updated)
                device.update_config(updated)
                config = updated
            if config and dps_by_device[device_id]:
                schema = schema_from_dps(config, dps_by_device[device_id])
                if schema != config.get("discovered_dps", {}):
                    updated = dict(config)
                    updated["discovered_dps"] = schema
                    await self.store.add(updated)
                    device.update_config(updated)
                    dps_schema_changed = True

            availability[device_id] = device.available
            # Backoff: si el device falla muchas veces, ajustar interval dinámicamente
            if device.consecutive_failures >= MAX_POLL_FAILURES:
                _LOGGER.debug(
                    "Device %s has %d consecutive failures — backing off",
                    device_id,
                    device.consecutive_failures,
                )

        # Ajustar update_interval dinámicamente según estado general de dispositivos
        self._adjust_poll_interval()
        self._schedule_lan_recovery_if_needed()

        if dps_schema_changed:
            self._notify_entity_refresh()

        return {
            "devices": self.store.all(),
            "dps": dps_by_device,
            "available": availability,
        }

    def _schedule_lan_recovery_if_needed(self) -> None:
        """Rescan LAN only after persistent failures, never every poll."""
        if not any(
            device.consecutive_failures >= MAX_POLL_FAILURES
            for device in self.devices.values()
        ):
            return
        now = time.monotonic()
        if (
            self._recovery_scan_task is not None
            and not self._recovery_scan_task.done()
        ) or now - self._last_recovery_scan < BACKOFF_POLL_INTERVAL:
            return
        self._last_recovery_scan = now
        self._recovery_scan_task = self.hass.async_create_task(
            self._async_recover_lan_addresses()
        )

    async def _async_recover_lan_addresses(self, proactive: bool = False) -> None:
        """Use Tuya broadcasts/scanning to repair a changed DHCP address."""
        from .discovery import async_scan_network

        async with self._lan_refresh_lock:
            _LOGGER.info(
                "%s Tuya LAN addresses by device ID/MAC",
                "Refreshing" if proactive else "Recovering persistent-failure",
            )
            try:
                # Each config entry uses a scoped store, but LAN discovery is
                # global. Use the singleton inventory so a DHCP change for
                # any Tuya MAC can be repaired by the single periodic scan.
                inventory = TuyaDeviceStore(self.hass)
                await inventory.async_load()
                from .models import TuyaDeviceConfig

                # A cloud-only/public IP is intentionally not a TCP endpoint.
                # In that case a listener-only refresh cannot repair the
                # record; scan the local subnet until broadcast discovery
                # associates the device ID with its actual LAN address.
                missing_lan_host = any(
                    not TuyaDeviceConfig.from_dict(config).has_host
                    for config in inventory.all().values()
                )
                found = await async_scan_network(
                    self.hass,
                    list(inventory.all().values()),
                    full_subnet_scan=not proactive or missing_lan_host,
                    retry_device_ids={
                        device_id for device_id, device in self.devices.items()
                        if device.consecutive_failures >= MAX_POLL_FAILURES
                    } if not proactive else None,
                )
                changed = 0
                for config in found:
                    if config.get("synced") and config.get("device_id"):
                        previous = inventory.get(config["device_id"])
                        if previous and (
                            previous.get("host") != config.get("host")
                            or previous.get("ip") != config.get("ip")
                        ):
                            await inventory.add(config)
                            changed += 1
                            # Sync ConfigEntry data
                            for entry in self.hass.config_entries.async_entries(DOMAIN):
                                if entry.data and entry.data.get(CONF_DEVICE_ID) == config["device_id"]:
                                    new_data = dict(entry.data)
                                    new_data[CONF_HOST] = config.get("host") or config.get("ip")
                                    new_data["ip"] = config.get("ip") or config.get("host")
                                    self.hass.config_entries.async_update_entry(entry, data=new_data)
                                    break
                if changed:
                    _LOGGER.info("Recovered %d Tuya LAN address(es) after rescan", changed)
                    for coordinator in self.hass.data.get(DOMAIN, {}).values():
                        if isinstance(coordinator, OmniTuyaLocalCoordinator):
                            await coordinator.async_reload_devices()
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("Automatic Tuya LAN recovery scan failed: %s", err)

    def _adjust_poll_interval(self) -> None:
        """Reducir frecuencia de poll si todos los dispositivos están unavailable.

        Si hay al menos un alarm_kit configurado y disponible, se usa un intervalo
        reducido (5 s) para capturar el trigger PIR efímero del sensor solar (DPS 106).
        """
        if not self.devices:
            return
        all_failed = all(
            d.consecutive_failures >= MAX_POLL_FAILURES
            for d in self.devices.values()
        )
        # Detectar si hay algún alarm_kit activo
        has_alarm_kit = any(
            cfg.get("device_type") == "alarm_kit" and cfg.get("enabled", True)
            for cfg in self.store.all().values()
        )
        if all_failed:
            target_seconds = BACKOFF_POLL_INTERVAL
        elif has_alarm_kit:
            target_seconds = _ALARM_KIT_POLL_INTERVAL
        else:
            target_seconds = DEFAULT_POLL_INTERVAL
        desired = timedelta(seconds=target_seconds)
        if self.update_interval != desired:
            self.update_interval = desired
            _LOGGER.debug(
                "Poll interval adjusted to %ss (all_failed=%s, has_alarm_kit=%s)",
                target_seconds, all_failed, has_alarm_kit,
            )

    async def _ensure_devices(self) -> None:
        """Sincronizar el dict de devices con la store."""
        from .models import sanitize_device_config

        configured = self.store.all()
        for device_id, config in list(configured.items()):
            sanitized, changed = sanitize_device_config(config)
            if changed:
                self.hass.async_create_task(self.store.add(sanitized))
                configured[device_id] = sanitized
                config = sanitized

            if not config.get("enabled", True):
                await self._async_discard_device(device_id)
                continue
            if device_id not in self.devices:
                self.devices[device_id] = OmniTuyaDevice(
                    self.hass, config, on_push=self._handle_push_update
                )
            else:
                # Actualizar config si cambió (p.ej. nueva IP)
                self.devices[device_id].update_config(config)
        # Eliminar devices ya no configurados
        for device_id in list(self.devices):
            if device_id not in configured or not configured[device_id].get("enabled", True):
                await self._async_discard_device(device_id)

    async def _async_discard_device(self, device_id: str) -> None:
        device = self.devices.pop(device_id, None)
        if device is not None:
            await self.hass.async_add_executor_job(device.close)

    async def async_add_device(self, config: dict[str, Any]) -> dict[str, Any]:
        stored = await self.store.add(config)
        dev_id = stored["device_id"]
        if dev_id in self.devices:
            self.devices[dev_id].update_config(stored)
        else:
            self.devices[dev_id] = OmniTuyaDevice(
                self.hass, stored, on_push=self._handle_push_update
            )
        await self.async_request_refresh()
        self._notify_entity_refresh()
        return stored

    async def async_add_devices(self, configs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        stored = await self.store.add_many(configs)
        for config in stored:
            dev_id = config["device_id"]
            if dev_id in self.devices:
                self.devices[dev_id].update_config(config)
            else:
                self.devices[dev_id] = OmniTuyaDevice(
                    self.hass, config, on_push=self._handle_push_update
                )
        await self.async_request_refresh()
        self._notify_entity_refresh()
        return stored

    async def async_remove_device(self, device_id: str) -> bool:
        await self._async_discard_device(device_id)
        removed = await self.store.remove(device_id)
        await self.async_request_refresh()
        self._notify_entity_refresh()
        return removed

    async def async_reload_devices(self) -> None:
        """Recargar todos los devices desde la store y refrescar entidades."""
        # Actualizar configs de devices existentes antes de limpiar
        await self.store.async_load()
        configured = self.store.all()
        from homeassistant.helpers import device_registry as dr
        device_registry = dr.async_get(self.hass)

        # Actualizar los existentes primero
        for dev_id, config in configured.items():
            if dev_id in self.devices:
                self.devices[dev_id].update_config(config)
            
            # Sincronizar el nombre con el Device Registry de HA
            new_name = config.get("name")
            if new_name:
                device = device_for_entry(device_registry, dev_id, self.entry.entry_id)
                # Home Assistant renamed ``original_name`` to ``name`` in its
                # device-registry model.  Keep compatibility with both APIs;
                # accessing the removed field previously made cloud sync fail
                # before devices could be reloaded.
                if device:
                    registry_name = getattr(
                        device, "original_name", getattr(device, "name", None)
                    )
                    if registry_name != new_name:
                        if hasattr(device, "original_name"):
                            device_registry.async_update_device(
                                device.id, original_name=new_name
                            )
                        else:
                            device_registry.async_update_device(
                                device.id, name=new_name
                            )

        # Eliminar los que ya no existen
        for dev_id in list(self.devices):
            if dev_id not in configured:
                await self._async_discard_device(dev_id)
        # Agregar los nuevos
        for dev_id, config in configured.items():
            if dev_id not in self.devices and config.get("enabled", True):
                self.devices[dev_id] = OmniTuyaDevice(
                    self.hass, config, on_push=self._handle_push_update
                )
        await self.async_request_refresh()
        try:
            from . import async_cleanup_device_entities
            await async_cleanup_device_entities(self.hass, self)
        except Exception as err:
            _LOGGER.debug("Could not run entity cleanup during reload: %s", err)
        self._notify_entity_refresh()

    async def async_setup(self) -> None:
        """Configurar e iniciar tareas en segundo plano del coordinator."""
        domain_data = self.hass.data.setdefault(DOMAIN, {})
        # One set of UDP sockets is shared by every config entry.  Starting a
        # listener per device causes port contention on reload and prevents
        # broadcasts from reaching every coordinator.
        transports = domain_data.get("_lan_udp_transports")
        if transports is None:
            from .discovery import async_start_udp_listener

            def _dispatch_discovery(
                device_id: str, ip: str, version: str, dps: dict[str, Any] | None = None
            ) -> None:
                for value in self.hass.data.get(DOMAIN, {}).values():
                    if isinstance(value, OmniTuyaLocalCoordinator):
                        value._handle_discovered_device(device_id, ip, version, dps)

            transports = await async_start_udp_listener(self.hass, _dispatch_discovery)
            domain_data["_lan_udp_transports"] = transports
        self._udp_transports = transports
        discovery_owner = domain_data.get("_lan_discovery_owner")
        if discovery_owner in (None, self.entry.entry_id) and self._periodic_discovery_unsub is None:
            domain_data["_lan_discovery_owner"] = self.entry.entry_id
            async def _periodic_lan_discovery(_now) -> None:
                await self._async_recover_lan_addresses(proactive=True)

            self._periodic_discovery_unsub = async_track_time_interval(
                self.hass,
                _periodic_lan_discovery,
                timedelta(seconds=DEFAULT_DISCOVERY_INTERVAL),
            )
        from .models import TuyaDeviceConfig

        if domain_data.get("_lan_discovery_owner") == self.entry.entry_id and any(
            not TuyaDeviceConfig.from_dict(config).has_host
            for config in self.store.all().values()
        ):
            # Start recovery as soon as the LAN listener is ready; do not make
            # a newly imported device wait for the first periodic scan tick.
            self.hass.async_create_task(
                self._async_recover_lan_addresses(proactive=True)
            )

    def _handle_discovered_device(
        self, device_id: str, ip: str, version: str, dps: dict[str, Any] | None = None
    ) -> None:
        """Callback para manejar el descubrimiento de un dispositivo."""
        config = self.store.get(device_id)
        if not config:
            # After a reset/re-pair Tuya can assign a new LAN device ID. Keep
            # HA's stable inventory key and resolve the broadcast ID to it.
            config = next(
                (
                    item
                    for item in self.store.all().values()
                    if device_id in (item.get("lan_device_id"), item.get("cloud_id"))
                ),
                None,
            )
        target_ids = [config.get("device_id")] if config else []
        for tid in target_ids:
            cfg = self.store.get(tid)
            if not cfg:
                continue
            current_ip = cfg.get("host") or cfg.get("ip") or ""
            current_version = cfg.get("version") or "3.3"

            needs_update = False
            updated = dict(cfg)

            if ip and current_ip != ip:
                _LOGGER.info(
                    "Device %s dynamic IP changed: %s → %s. Updating automatically.",
                    tid, current_ip, ip,
                )
                updated["host"] = ip
                updated["ip"] = ip
                needs_update = True

            if version and str(version) != str(current_version):
                _LOGGER.info(
                    "Device %s protocol version changed: %s → %s. Updating automatically.",
                    tid, current_version, version,
                )
                updated["version"] = str(version)
                needs_update = True

            device = self.devices.get(tid)
            if device:
                # Actualizar inmediatamente la configuración en memoria y resetear cliente
                if (
                    (ip and device.config.host != ip)
                    or device.config.lan_device_id != (updated.get("lan_device_id") or tid)
                ):
                    device.update_config(updated)
                    device._invalidate_client()

                if dps and isinstance(dps, dict):
                    device._mark_online()
                    device._last_dps.update(dps)
                    self._handle_push_update(tid, dps)
                elif device.is_sleep_device:
                    device._mark_online()
                    self.hass.async_create_task(self._async_poll_woken_device(tid))

            if needs_update:
                self.hass.async_create_task(self._async_update_device(updated))

    async def _async_poll_woken_device(self, device_id: str) -> None:
        """Sondear inmediatamente un dispositivo a batería tras recibir su broadcast de despertar."""
        device = self.devices.get(device_id)
        if not device:
            return
        try:
            dps = await asyncio.wait_for(
                self.hass.async_add_executor_job(device._sync_status),
                # ``_sync_status`` uses TinyTuya's three-second socket timeout
                # (and can retry once).  A two-second outer timeout cancelled
                # legitimate replies from a door sensor just after wake-up.
                timeout=8.0,
            )
            if dps and isinstance(dps, dict):
                device._mark_online()
                device._last_dps.update(dps)
                device._last_status_at = time.monotonic()
                self._handle_push_update(device_id, dps)
                _LOGGER.debug("Immediate poll on wakeup succeeded for %s: %s", device_id, dps)
        except Exception as err:
            _LOGGER.debug("Immediate poll on wakeup for %s: %s", device_id, err)

    async def _async_update_device(self, config: dict[str, Any]) -> None:
        await self.store.add(config)
        
        # Sincronizar datos con ConfigEntry para que la IP persista en Home Assistant
        dev_id = config.get("device_id")
        ip = config.get("host") or config.get("ip")
        if dev_id and ip:
            for entry in self.hass.config_entries.async_entries(DOMAIN):
                if entry.data and entry.data.get(CONF_DEVICE_ID) == dev_id:
                    new_data = dict(entry.data)
                    if new_data.get(CONF_HOST) != ip or new_data.get("ip") != ip:
                        new_data[CONF_HOST] = ip
                        new_data["ip"] = ip
                        self.hass.config_entries.async_update_entry(entry, data=new_data)
                        break

            # Actualizar configuration_url en el DeviceRegistry de Home Assistant
            try:
                from homeassistant.helpers import device_registry as dr
                dreg = dr.async_get(self.hass)
                device_entry = device_for_entry(dreg, dev_id, self.entry.entry_id)
                if device_entry and device_entry.configuration_url != f"http://{ip}":
                    dreg.async_update_device(device_entry.id, configuration_url=f"http://{ip}")
            except Exception as err:
                _LOGGER.debug("Could not update device registry URL for %s: %s", dev_id, err)

        await self.async_reload_devices()

    async def async_shutdown(self) -> None:
        await super().async_shutdown()
        tasks = list(self._verification_tasks.values())
        if self._recovery_scan_task is not None:
            tasks.append(self._recovery_scan_task)
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self._verification_tasks.clear()
        self._recovery_scan_task = None
        if self._state_tracker_unsub is not None:
            self._state_tracker_unsub()
            self._state_tracker_unsub = None
        if self._periodic_discovery_unsub is not None:
            self._periodic_discovery_unsub()
            self._periodic_discovery_unsub = None
            if self.hass.data.get(DOMAIN, {}).get("_lan_discovery_owner") == self.entry.entry_id:
                self.hass.data[DOMAIN].pop("_lan_discovery_owner", None)
        # __init__.async_unload_entry removes this coordinator from hass.data
        # before calling us.  Close the shared sockets only after the final
        # entry is gone; otherwise a reload of one device breaks discovery for
        # all the others.
        has_other_coordinators = any(
            isinstance(value, OmniTuyaLocalCoordinator)
            for value in self.hass.data.get(DOMAIN, {}).values()
        )
        if not has_other_coordinators:
            transports = self.hass.data.get(DOMAIN, {}).pop(
                "_lan_udp_transports", self._udp_transports
            )
            for transport in transports:
                try:
                    transport.close()
                except Exception:
                    pass
        self._udp_transports = []
        for device in self.devices.values():
            try:
                await self.hass.async_add_executor_job(device.close)
            except Exception:
                pass
        self.devices.clear()

    def register_entity_refresh_callback(self, cb) -> None:
        """Registrar callback para recarga de entidades. Evita duplicados (Bug #8)."""
        cb_id = id(cb)
        if cb_id not in self._registered_callback_ids:
            self._entity_refresh_callbacks.append(cb)
            self._registered_callback_ids.add(cb_id)

    def _notify_entity_refresh(self) -> None:
        for cb in list(self._entity_refresh_callbacks):
            self.hass.async_create_task(cb())

    @callback
    def _handle_push_update(self, device_id: str, dps: dict[str, Any]) -> None:
        """Callback ejecutado desde el event loop cuando el listener TCP recibe un push."""
        if not self.data:
            self.data = {"devices": self.store.all(), "dps": {}, "available": {}}
        
        if device_id not in self.data["dps"]:
            self.data["dps"][device_id] = {}

        t = time.time()
        dps_copy = dict(dps)
        dps_copy["_push_time"] = t
        for k in dps.keys():
            dps_copy[f"_push_time_{k}"] = t
        
        self.data["dps"][device_id].update(dps_copy)
        self.data["available"][device_id] = True
        
        _LOGGER.debug("Coordinator updated state for %s from push: %s", device_id, dps_copy)
        self.async_set_updated_data(self.data)

    def get_device_config(self, device_id: str) -> dict[str, Any] | None:
        return self.store.get(device_id)

    def dps_value(self, device_id: str, dps_id: str | int = "1") -> Any:
        dev_dps = (self.data or {}).get("dps", {}).get(device_id)
        if not dev_dps and device_id in self.devices:
            dev_dps = self.devices[device_id].dps
        if not dev_dps or not isinstance(dev_dps, dict):
            return None

        str_id = str(dps_id)
        if str_id in dev_dps:
            return dev_dps[str_id]
        try:
            int_id = int(dps_id)
            if int_id in dev_dps:
                return dev_dps[int_id]
        except (ValueError, TypeError):
            pass

        return None

    def is_available(self, device_id: str) -> bool:
        device = self.devices.get(device_id)
        if device and device.is_sleep_device:
            return device.available
        return bool((self.data or {}).get("available", {}).get(device_id))

    def _publish_device_state(self, device_id: str, device: OmniTuyaDevice) -> None:
        """Publish the cached state after a LAN acknowledgement or fresh read."""
        data = self.data or {"devices": self.store.all(), "dps": {}, "available": {}}
        data.setdefault("dps", {})[device_id] = device.dps
        data.setdefault("available", {})[device_id] = device.available
        self.async_set_updated_data(data)

    def _cancel_command_verification(self, device_id: str) -> None:
        """Cancel any pending post-command verification before a new command runs."""
        active = self._verification_tasks.pop(device_id, None)
        if active and not active.done():
            active.cancel()

    def _schedule_command_verification(self, device_id: str, device: OmniTuyaDevice) -> None:
        """Read only the commanded device; never block the service call."""
        self._cancel_command_verification(device_id)

        async def _verify() -> None:
            # Most Tuya switches apply a local command in well under a second.
            # Do not overwrite HA with the requested value: publish only a
            # fresh DPS response from the same LAN device.
            try:
                await asyncio.sleep(0.6)
                before = device.last_status_at
                await device.async_status()
                if device.last_status_at > before:
                    self._publish_device_state(device_id, device)
            except asyncio.CancelledError:
                return
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("Background command verification failed for %s: %s", device_id, err)

        self._verification_tasks[device_id] = self.hass.async_create_task(_verify())

    async def async_set_status(self, device_id: str, value: bool, dps_id: int = 1) -> bool:
        await self._ensure_devices()
        device = self.devices.get(device_id)
        if not device:
            raise HomeAssistantError("Tuya device is not configured")
        if hasattr(self, "_cancel_command_verification"):
            self._cancel_command_verification(device_id)
        ok = await device.async_set_status(value, dps_id)
        self._publish_device_state(device_id, device)
        self._schedule_command_verification(device_id, device)
        if not ok:
            raise HomeAssistantError("Tuya device did not confirm the command; check LAN diagnostics")
        return ok

    async def async_set_value(self, device_id: str, dps_id: int, value: Any) -> bool:
        await self._ensure_devices()
        device = self.devices.get(device_id)
        if not device:
            raise HomeAssistantError("Tuya device is not configured")
        if hasattr(self, "_cancel_command_verification"):
            self._cancel_command_verification(device_id)
        ok = await device.async_set_value(dps_id, value)
        self._publish_device_state(device_id, device)
        self._schedule_command_verification(device_id, device)
        if not ok:
            raise HomeAssistantError("Tuya device did not confirm the command; check LAN diagnostics")
        return ok

    async def async_set_values(self, device_id: str, dps_dict: dict[str, Any]) -> bool:
        await self._ensure_devices()
        device = self.devices.get(device_id)
        if not device:
            raise HomeAssistantError("Tuya device is not configured")
        if hasattr(self, "_cancel_command_verification"):
            self._cancel_command_verification(device_id)
        ok = await device.async_set_values(dps_dict)
        self._publish_device_state(device_id, device)
        self._schedule_command_verification(device_id, device)
        if not ok:
            raise HomeAssistantError("Tuya device did not confirm the command; check LAN diagnostics")
        return ok

    async def async_set_manual_feed_portions(self, device_id: str, portions: int) -> None:
        """Persist the selected manual-feed amount without sending a command.

        The amount is a Home Assistant preference.  It must survive a restart,
        DHCP address changes, and rediscovery of the same Tuya hardware ID.
        """
        config = self.store.get(device_id)
        if not config:
            raise ValueError(f"Tuya device {device_id} is not registered")
        updated = dict(config)
        updated["manual_feed_portions"] = portions
        await self.store.add(updated)
        if device_id in self.devices:
            self.devices[device_id].update_config(updated)

    async def async_fetch_raw_dps(self, device_id: str) -> dict[str, Any]:
        """Obtener DPS en tiempo real para diagnóstico."""
        await self._ensure_devices()
        device = self.devices.get(device_id)
        if not device:
            return {}
        return await device.async_fetch_raw_dps()

    async def async_test_device(self, device_id: str) -> dict[str, Any]:
        """Probar conectividad LAN de un dispositivo y retornar resultado."""
        await self._ensure_devices()
        device = self.devices.get(device_id)
        if not device:
            config = self.store.get(device_id)
            if not config:
                return {"success": False, "error": "device_not_found"}
            device = OmniTuyaDevice(self.hass, config)

        if not device.config.has_host:
            return {
                "success": False,
                "device_id": device_id,
                "host": "",
                "version": device.config.version,
                "error": "no_lan_host",
            }

        res = await device.async_fetch_raw_dps()
        if OmniTuyaDevice._status_dps(res):
            # A successful diagnostic probe is also a real LAN state update.
            # Previously the test returned all DPS but left the live entity
            # coordinator marked unavailable, which made a reachable dimmer
            # look broken until a later normal poll happened to succeed.
            device._merge_dps(res["dps"])
            device._last_status_at = time.monotonic()
            device._mark_online()
            config = self.store.get(device_id)
            if config:
                schema = schema_from_dps(config, device.dps)
                if schema != config.get("discovered_dps", {}):
                    updated = dict(config)
                    updated["discovered_dps"] = schema
                    await self.store.add(updated)
                    device.update_config(updated)
                    self._notify_entity_refresh()
            self._publish_device_state(device_id, device)
            return {
                "success": True,
                "device_id": device_id,
                "host": device.config.effective_host,
                "version": device.config.version,
                "dps": res["dps"],
            }
        return {
            "success": False,
            "device_id": device_id,
            "host": device.config.effective_host,
            "version": device.config.version,
            "error": res.get("error") if isinstance(res, dict) else "no_response",
            "raw": res,
        }
