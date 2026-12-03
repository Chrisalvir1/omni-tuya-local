from __future__ import annotations

import asyncio
import logging
import threading
import time
from functools import wraps
from typing import Any

from homeassistant.core import HomeAssistant

from .models import TuyaDeviceConfig
from .dps import query_dps_ids

_LOGGER = logging.getLogger(__name__)

# TinyTuya's socket timeout is 3 seconds. The outer asyncio timeout must be
# longer than that (and include TinyTuya's socket retry) or HA cancels healthy,
# but slow, Wi-Fi devices before the LAN request can finish.
_TUYA_TIMEOUT = 8
_COMMAND_TIMEOUT = 8
_MAX_STATUS_ATTEMPTS = 2
# A single lost Wi-Fi packet must not flip every entity to unavailable.
_UNAVAILABLE_AFTER_FAILURES = 3


def _serialize_lan_io(method):
    """Keep executor workers serialized even when their async caller times out."""
    @wraps(method)
    def locked(self, *args, **kwargs):
        with self._io_lock:
            return method(self, *args, **kwargs)
    return locked


class OmniTuyaDevice:
    def __init__(
        self,
        hass: HomeAssistant,
        config: dict[str, Any],
        on_push: Any | None = None
    ) -> None:
        self.hass = hass
        self.config = TuyaDeviceConfig.from_dict(config)
        # Only a real LAN status() response populates runtime DPS. Cloud
        # function/status codes have a different identity space.
        self._last_dps: dict[str, Any] = {}
        self.device_id = self.config.device_id
        self._on_push = on_push
        # The regular status polling client must never be shared with the
        # persistent push listener.  A Tuya device has only one request/answer
        # stream per socket; using ``status()`` and ``receive()`` concurrently
        # on it can make the listener miss every event after the device has
        # rebooted or briefly lost Wi-Fi.
        self._tuya = None
        self._push_tuya = None
        self._available = True if self.is_sleep_device else False
        self._last_status_at: float = 0.0
        self._lock_obj: asyncio.Lock | None = None
        self._io_lock = threading.RLock()
        self._pending_commands: int = 0
        self._inflight_io_future: asyncio.Future[Any] | None = None
        self._consecutive_failures: int = 0
        self._last_error_detail: str = ""
        self.last_command_error = ""
        self._runtime_version: str | None = None
        self._detected_protocol_version: str | None = None
        self._probed_config_version: str = ""
        self._probe_cursor = 0
        
        self._listening = False
        self._push_reconnect_requested = threading.Event()
        if self.config.device_type == "alarm_kit":
            self._start_push_listener()

    @property
    def is_sleep_device(self) -> bool:
        """Determinar si el dispositivo funciona a batería y entra en modo de reposo profundo."""
        if self.config.device_type in (
            "door_sensor", "window_sensor", "motion_sensor", "water_leak_sensor",
            "smoke_sensor", "gas_sensor", "vibration_sensor", "battery_sensor"
        ):
            return True
        if self.config.category in ("mcs", "cs", "pir", "sjcj", "ywbj", "rqbj", "szj", "sos"):
            return True
        return False

    @property
    def available(self) -> bool:
        if self.is_sleep_device:
            return bool(self._last_status_at and time.monotonic() - self._last_status_at < 86400)
        return self._available

    @property
    def dps(self) -> dict[str, Any]:
        return dict(self._last_dps)

    @property
    def last_status_at(self) -> float:
        """Monotonic timestamp of the last actual LAN DPS response."""
        return self._last_status_at

    @property
    def _lock(self) -> asyncio.Lock:
        if self._lock_obj is None:
            self._lock_obj = asyncio.Lock()
        return self._lock_obj

    @property
    def _command_lock(self) -> asyncio.Lock:
        # Polls, diagnostics and writes share both the async and worker locks.
        return self._lock

    @property
    def consecutive_failures(self) -> int:
        return self._consecutive_failures

    @property
    def last_error_detail(self) -> str:
        return self._last_error_detail

    @property
    def detected_protocol_version(self) -> str | None:
        """A verified LAN protocol that the coordinator should persist."""
        return self._detected_protocol_version

    def update_config(self, config: dict[str, Any]) -> None:
        """Actualizar configuración del dispositivo (ej: nueva IP, versión, o local key) sin reconstruir."""
        old_host = self.config.host
        old_lan_device_id = self.config.lan_device_id
        old_version = self.config.version
        old_local_key = self.config.local_key
        old_device_type = self.config.device_type
        old_gateway = (self.config.gateway_host, self.config.gateway_local_key, self.config.gateway_id, self.config.node_id)
        
        self.config = TuyaDeviceConfig.from_dict(config)
        
        if (
            self.config.host != old_host
            or self.config.lan_device_id != old_lan_device_id
            or self.config.version != old_version
            or self.config.local_key != old_local_key
            or old_gateway != (self.config.gateway_host, self.config.gateway_local_key, self.config.gateway_id, self.config.node_id)
        ):
            # IP, versión o local key cambió — invalidar cliente para forzar reconexión
            stale_client = self._tuya
            self._tuya = None
            if stale_client is not None:
                async def _close_stale_client() -> None:
                    def _close() -> None:
                        with self._io_lock:
                            stale_client.close()
                    await self.hass.async_add_executor_job(_close)

                self.hass.async_create_task(_close_stale_client())
            self._runtime_version = None
            self._detected_protocol_version = None
            self._probed_config_version = ""
            _LOGGER.info(
                "Device %s config updated (LAN ID: %s → %s, IP: %s → %s, Ver: %s → %s), reconnecting",
                self.device_id, old_lan_device_id, self.config.lan_device_id,
                old_host, self.config.host, old_version, self.config.version,
            )
            # The listener owns a separate socket and must rebuild it with the
            # new address/key/version too.  ``receive`` has a five-second
            # timeout, so this is picked up promptly without touching a socket
            # from a different thread.
            self._push_reconnect_requested.set()

        # A device may have been imported as generic and later corrected to
        # alarm_kit from the integration service.  Start the listener at that
        # moment instead of requiring a Home Assistant restart.
        if self.config.device_type == "alarm_kit" and old_device_type != "alarm_kit":
            self._start_push_listener()
        elif old_device_type == "alarm_kit" and self.config.device_type != "alarm_kit":
            self._listening = False
            self._push_reconnect_requested.set()

    def _build_tuya(self, version: str | None = None):
        """Construir cliente TinyTuya. Siempre crea instancia nueva."""
        import tinytuya

        if not self.config.has_host:
            raise ValueError(f"Device {self.device_id} has no IP address configured")

        effective_version = version or self._runtime_version or self.config.version or "3.3"
        if self.config.is_sub_device:
            parent = tinytuya.Device(
                dev_id=self.config.gateway_id,
                address=self.config.effective_host,
                local_key=self.config.gateway_local_key or self.config.local_key,
                version=float(effective_version),
            )
            parent.set_socketPersistent(False)
            parent.set_socketTimeout(3.0)
            parent.set_socketRetryLimit(1)
            device = tinytuya.Device(
                dev_id=self.config.lan_device_id or self.device_id,
                cid=self.config.node_id,
                parent=parent,
            )
        else:
            device = tinytuya.Device(
                dev_id=self.config.lan_device_id or self.device_id,
                address=self.config.host,
                local_key=self.config.local_key,
                version=float(effective_version),
            )
            device.set_socketPersistent(False)
            device.set_socketTimeout(1.5 if self.is_sleep_device else 2.0)
            device.set_socketRetryLimit(1)
        return device

    def _get_or_build_tuya(self):
        """Obtener cliente existente o construir uno nuevo."""
        if self._tuya is None:
            self._tuya = self._build_tuya()
        return self._tuya

    def _invalidate_client(self) -> None:
        """Descartar cliente actual para que se reconstruya en el próximo uso."""
        self._tuya = None

    @_serialize_lan_io
    def _sync_status(self) -> dict[str, Any] | None:
        """Llamada síncrona a tinytuya.status(). Retorna dps o None."""
        device = self._get_or_build_tuya()
        raw = device.status()
        if self._status_dps(raw):
            self._last_error_detail = ""
            return dict(raw["dps"])

        code = str(raw.get("Err", "")) if isinstance(raw, dict) else ""
        if code in {"901", "902", "904", "905", "914"}:
            self._last_error_detail = self._response_error(raw)
            return None

        if raw and isinstance(raw, dict):
            self._last_error_detail = self._response_error(raw)
            _LOGGER.debug("Tuya device %s status returned no dps: %s", self.device_id, self._last_error_detail)
        else:
            self._last_error_detail = "No usable LAN state response"
            _LOGGER.debug("Tuya device %s status returned empty response: %s", self.device_id, self._last_error_detail)
        return None

    @_serialize_lan_io
    def _sync_updatedps(self):
        response = self._get_or_build_tuya().updatedps(query_dps_ids(self.config.as_dict()))
        if self._status_dps(response):
            self._last_error_detail = ""
            return dict(response["dps"])
        self._last_error_detail = "updatedps: " + self._response_error(response)
        return None

    async def _read_status(self, timeout: float, *, fallback: bool = True):
        result = await self._run_lan_io(self._sync_status, timeout)
        network_error = any(code in self._last_error_detail for code in ("901", "902", "904", "905", "914"))
        if result is not None or network_error or not fallback:
            return result
        return await self._run_lan_io(self._sync_updatedps, timeout)

    @staticmethod
    def _status_dps(raw: Any) -> bool:
        return (
            isinstance(raw, dict) and "Error" not in raw and not raw.get("Err")
            and isinstance(raw.get("dps"), dict) and bool(raw["dps"])
        )

    def _mark_online(self) -> None:
        was_unavailable = not self._available
        self._available = True
        self._consecutive_failures = 0
        self._last_error_detail = ""
        # A device can answer regular status requests again while its old
        # persistent event socket is still half-open after a Wi-Fi/router
        # outage. Recreate that socket as soon as LAN polling recovers so
        # alarm PIR events do not remain silently disconnected until HA is
        # restarted again.
        if was_unavailable and self.config.device_type == "alarm_kit":
            self._push_reconnect_requested.set()

    @staticmethod
    def _is_alarm_trigger_value(value: Any) -> bool:
        """Return whether a solar-alarm PIR DPS value represents a trigger."""
        if isinstance(value, bool):
            return not value
        return str(value).lower() in {"0", "false", "off", "closed"}

    def _notify_polled_alarm_trigger(
        self, previous: dict[str, Any], current: dict[str, Any]
    ) -> None:
        """Provide a safe fallback when an alarm's TCP push reconnects late.

        DPS 101/106 report a short active-low pulse.  Normally the dedicated
        push listener catches it, but after a network interruption some
        devices resume answering ``status()`` before accepting a new push
        socket.  A transition seen in the regular poll is still a real event.
        Initial state is deliberately ignored to avoid creating a false motion
        event every time Home Assistant starts.
        """
        if self.config.device_type != "alarm_kit" or self._on_push is None:
            return
        for dps_id in ("101", "106"):
            if dps_id not in previous or dps_id not in current:
                continue
            if (
                not self._is_alarm_trigger_value(previous[dps_id])
                and self._is_alarm_trigger_value(current[dps_id])
            ):
                _LOGGER.debug(
                    "Detected solar alarm PIR event for %s via status polling (DPS %s)",
                    self.device_id,
                    dps_id,
                )
                self._on_push(self.device_id, {dps_id: current[dps_id]})

    def _mark_failure(self, reason: Exception | str | None) -> None:
        """Apply availability hysteresis so brief Wi-Fi loss does not flap."""
        if self.is_sleep_device:
            # Los sensores a batería están en reposo profundo el 99% del tiempo;
            # un fallo de conexión TCP es el estado normal mientras duermen, no una desconexión.
            self._available = True
            return

        detail = (str(reason) if reason is not None else "") or "LAN request timed out or returned no response"
        self._last_error_detail = detail
        self._consecutive_failures += 1

        if self._consecutive_failures >= _UNAVAILABLE_AFTER_FAILURES:
            if self._available and self._consecutive_failures == _UNAVAILABLE_AFTER_FAILURES:
                _LOGGER.warning(
                    "Device %s (%s) unavailable after %d failed polls: %s",
                    self.device_id, self.config.host, self._consecutive_failures, detail,
                )
            self._available = False
        else:
            _LOGGER.debug(
                "Transient LAN failure for %s (%d/%d before unavailable): %s",
                self.device_id, self._consecutive_failures,
                _UNAVAILABLE_AFTER_FAILURES, detail,
            )


    @staticmethod
    def _command_accepted(response: Any) -> bool:
        """TinyTuya uses None for a valid empty ACK and dicts for LAN errors."""
        return response is None or (
            isinstance(response, dict)
            and "Error" not in response
            and not response.get("Err")
        )

    def _merge_dps(self, dps: dict[str, Any]) -> None:
        """Do not let a cached numeric switch alias mask a fresh named value."""
        normalized = {str(key): value for key, value in dps.items()}
        self._last_dps.update(normalized)

    def _apply_command_ack(self, response: Any, requested: dict[str, Any]) -> None:
        # The ACK can report the actual state; it takes precedence over intent.
        self._last_dps.update(requested)
        if isinstance(response, dict) and isinstance(response.get("dps"), dict):
            self._merge_dps(response["dps"])

    @staticmethod
    def _response_error(response: Any) -> str:
        code = str(response.get("Err", "unknown")) if isinstance(response, dict) else "unknown"
        return f"Tuya LAN response failed (code {code if code.isdigit() else 'unknown'})"

    @_serialize_lan_io
    def _sync_set_status(self, value: bool, dps_id: int) -> Any:
        device = self._get_or_build_tuya()
        # TinyTuya set_status and set_value generate the same CONTROL payload.
        # Repeating the write cannot repair a key/protocol/network error.
        return device.set_status(value, dps_id, nowait=False)

    @_serialize_lan_io
    def _sync_set_value(self, dps_id: int, value: Any) -> Any:
        device = self._get_or_build_tuya()
        return device.set_value(dps_id, value, nowait=False)

    @_serialize_lan_io
    def _sync_set_values(self, dps_dict: dict[str, Any]) -> Any:
        device = self._get_or_build_tuya()
        return device.set_multiple_values(dps_dict, nowait=False)

    @_serialize_lan_io
    def _sync_probe_protocol_version(self, version: str) -> dict[str, Any] | None:
        """Read a candidate protocol without changing the live client or sending writes."""
        candidate = self._build_tuya(version)
        try:
            raw = candidate.status()
            if self._status_dps(raw):
                return dict(raw["dps"])
            return None
        finally:
            candidate.close()

    async def _async_probe_protocol_versions(self) -> tuple[str, dict[str, Any]] | None:
        # Give each read its own timeout. One slow protocol must not consume
        # the budget for the remaining candidates and discard their results.
        deadline = time.monotonic() + (25 if self.config.is_sub_device else _TUYA_TIMEOUT)
        versions = [v for v in ("3.4", "3.5", "3.3", "3.2", "3.1") if v != str(self.config.version)]
        for _ in versions:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or self._pending_commands:
                break
            version = versions[self._probe_cursor % len(versions)]
            self._probe_cursor += 1
            try:
                dps = await self._run_lan_io(
                    lambda version=version: self._sync_probe_protocol_version(version),
                    timeout=remaining,
                )
                if dps:
                    return version, dps
            except Exception:  # A failed read is not evidence of a compatible protocol.
                continue
        return None

    async def _run_lan_io(self, func: Any, timeout: float) -> Any:
        """Run synchronous TinyTuya I/O without piling up blocked executor threads.

        If a previous timed-out worker is still holding ``_io_lock``, await it
        briefly on the event loop instead of dispatching another thread that
        would block an executor worker.
        """
        deadline = time.monotonic() + timeout
        inflight = self._inflight_io_future
        if inflight is not None and not inflight.done():
            try:
                await asyncio.wait_for(asyncio.shield(inflight), timeout=min(timeout, 1.5))
            except asyncio.TimeoutError as err:
                raise asyncio.TimeoutError(
                    f"Device {self.device_id} previous LAN I/O worker still busy"
                ) from err
            except Exception:
                pass

        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise asyncio.TimeoutError("LAN request expired before dispatch")
        fut = asyncio.ensure_future(self.hass.async_add_executor_job(func))
        self._inflight_io_future = fut
        try:
            return await asyncio.wait_for(asyncio.shield(fut), timeout=remaining)
        finally:
            if fut.done() and self._inflight_io_future is fut:
                self._inflight_io_future = None

    async def async_status(self) -> dict[str, Any]:
        """Obtener estado del dispositivo con reintentos, timeout y prioridad para comandos."""
        async with self._lock:
            if not self.config.has_host:
                self._available = False
                return self.dps

            if self.is_sleep_device:
                # Dispositivo a batería en reposo: realizar sondeo rápido sin bloquear el hilo
                try:
                    dps = await self._read_status(_TUYA_TIMEOUT, fallback=False)
                    if dps is not None:
                        self._mark_online()
                        self._merge_dps(dps)
                        self._last_status_at = time.monotonic()
                except Exception:
                    pass
                self._available = True
                return self.dps

            last_err: Exception | None = None
            poll_timeout = 45 if self.config.is_sub_device else _TUYA_TIMEOUT
            for attempt in range(_MAX_STATUS_ATTEMPTS):
                if self._pending_commands > 0:
                    _LOGGER.debug(
                        "Yielding poll for %s to pending interactive command",
                        self.device_id,
                    )
                    return self.dps
                try:
                    dps = await self._read_status(poll_timeout)
                    if dps is not None:
                        previous_dps = dict(self._last_dps)
                        self._merge_dps(dps)
                        self._last_status_at = time.monotonic()
                        self._mark_online()
                        self._notify_polled_alarm_trigger(previous_dps, dps)
                        return self.dps
                    raise ConnectionError(self._last_error_detail or "Empty or invalid status response")
                except asyncio.TimeoutError as err:
                    last_err = err
                    _LOGGER.debug(
                        "Timeout polling %s (attempt %d/%d)",
                        self.device_id, attempt + 1, _MAX_STATUS_ATTEMPTS,
                    )
                    self._invalidate_client()
                except Exception as err:
                    last_err = err
                    _LOGGER.debug(
                        "Poll error for %s (attempt %d/%d): %s",
                        self.device_id, attempt + 1, _MAX_STATUS_ATTEMPTS, err,
                    )
                    self._invalidate_client()
                if attempt + 1 < _MAX_STATUS_ATTEMPTS:
                    if self._pending_commands > 0:
                        return self.dps
                    await asyncio.sleep(0.2)

            # Si todos los intentos fallaron y el error sugiere protocolo incompatible, probar versiones LAN alternativas
            # siempre que no haya un comando interactivo esperando.
            if (
                self._pending_commands == 0
                and any(err_term in self._last_error_detail for err_term in ("Check device key or version", "904", "914", "Unexpected Payload", "Error from device"))
                and self._probed_config_version != str(self.config.version)
            ):
                self._probed_config_version = str(self.config.version)
                probe = await self._async_probe_protocol_versions()
                if probe is None:
                    self._probed_config_version = ""
                if probe is not None:
                    version, dps = probe
                    self._runtime_version = version
                    self._detected_protocol_version = version
                    self._merge_dps(dps)
                    self._last_status_at = time.monotonic()
                    self._mark_online()
                    _LOGGER.info(
                        "Device %s responded with Tuya protocol %s; saving detected version",
                        self.device_id, version,
                    )
                    return self.dps

            self._mark_failure(last_err)
            return self.dps

    async def _async_execute_command(
        self,
        sync_fn: Any,
        expected_dps: dict[str, Any],
        error_label: str,
        timeout_is_error_msg: str | None = None,
    ) -> bool:
        """Execute an interactive device command with priority over polling."""
        self._pending_commands += 1
        timeout = 25 if self.config.is_sub_device else _COMMAND_TIMEOUT
        deadline = time.monotonic() + timeout
        try:
            async with asyncio.timeout(timeout), self._command_lock:
                if not self.config.has_host:
                    _LOGGER.error(
                        "Device %s has no IP — cannot send %s",
                        self.device_id,
                        error_label,
                    )
                    return False
                try:
                    response = await self._run_lan_io(sync_fn, max(0, deadline - time.monotonic()))
                    if not self._command_accepted(response):
                        raise ConnectionError(self._response_error(response))
                    self._apply_command_ack(response, expected_dps)
                    self.last_command_error = ""
                    return True
                except asyncio.TimeoutError:
                    if timeout_is_error_msg:
                        _LOGGER.error("%s %s", timeout_is_error_msg, self.device_id)
                        self.last_command_error = timeout_is_error_msg
                    else:
                        self.last_command_error = "Command response timed out; result unconfirmed"
                    self._invalidate_client()
                    return False
                except Exception as err:
                    _LOGGER.error(
                        "%s failed for %s: %s", error_label, self.device_id, err
                    )
                    self._invalidate_client()
                    self.last_command_error = self._response_error({}) if not str(err) else str(err)
                    return False
        except asyncio.TimeoutError:
            self.last_command_error = "Command expired while queued; result unconfirmed"
            return False
        finally:
            self._pending_commands = max(0, self._pending_commands - 1)

    async def async_set_status(self, value: bool, dps_id: int = 1) -> bool:
        """Enviar comando on/off al dispositivo."""
        return await self._async_execute_command(
            lambda: self._sync_set_status(value, dps_id),
            {str(dps_id): value},
            f"Command dps {dps_id}",
        )

    async def async_set_value(self, dps_id: int, value: Any) -> bool:
        """Enviar un valor arbitrario a un DPS."""
        return await self._async_execute_command(
            lambda: self._sync_set_value(dps_id, value),
            {str(dps_id): value},
            f"Value command dps {dps_id}",
        )

    async def async_set_values(self, dps_dict: dict[str, Any]) -> bool:
        """Enviar múltiples valores DPS al dispositivo en un solo payload."""
        if not dps_dict:
            return True
        stringified_dict = {str(k): v for k, v in dps_dict.items()}
        return await self._async_execute_command(
            lambda: self._sync_set_values(stringified_dict),
            stringified_dict,
            "Multiple values command",
            timeout_is_error_msg="Timeout sending multiple values to",
        )

    async def async_fetch_raw_dps(self) -> dict[str, Any]:
        """Obtener todos los DPS en tiempo real (para diagnóstico)."""
        async with self._lock:
            if not self.config.has_host:
                return {"error": "no_host"}
            try:
                @_serialize_lan_io
                def _get_raw(device):
                    return device._get_or_build_tuya().status()
                raw = await self._run_lan_io(
                    lambda: _get_raw(self),
                    45 if self.config.is_sub_device else _TUYA_TIMEOUT,
                )
                if raw and isinstance(raw, dict):
                    return raw
                return {"error": "invalid_response", "raw": raw}
            except Exception as err:
                _LOGGER.debug("fetch_raw_dps error for %s: %s", self.device_id, err)
                self._invalidate_client()
                return {"error": str(err) or "LAN diagnostic timed out"}

    @_serialize_lan_io
    def close(self) -> None:
        """Cerrar la conexión socket persistentemente abierta."""
        self._listening = False
        self._push_reconnect_requested.set()
        for client in (self._tuya,):
            try:
                if client:
                    client.close()
            except Exception:
                pass
        self._tuya = None
        # The push thread closes its own socket in its finally block.

    def _start_push_listener(self) -> None:
        if not self._listening:
            self._listening = True
            import threading
            threading.Thread(
                target=self._push_listener_loop,
                daemon=True,
                name=f"TuyaPush_{self.device_id}"
            ).start()
            _LOGGER.info("Started Tuya TCP Push Listener for %s", self.device_id)

    def _apply_push_dps(self, dps: dict[str, Any]) -> None:
        if not self._listening:
            return
        self._merge_dps(dps)
        self._mark_online()
        self._last_status_at = time.monotonic()
        if self._on_push:
            self._on_push(self.device_id, dps)

    def _push_listener_loop(self) -> None:
        """Hilo dedicado (daemon) para escuchar eventos push TCP en tiempo real."""
        while self._listening:
            if not self.config.has_host:
                time.sleep(2)
                continue

            listener = None
            try:
                # Consume the reconnect request for this attempt before the
                # client is created.  A configuration update that happens
                # while it is connecting must remain set for the next loop.
                self._push_reconnect_requested.clear()
                # Do not use ``self._tuya`` here: async_status() runs in an
                # executor and may send a poll at the same instant.  Keeping
                # this client private to the listener makes reconnecting after
                # a power outage deterministic.
                listener = self._build_tuya()
                listener.set_socketPersistent(True)
                listener.set_socketTimeout(5.0)
                self._push_tuya = listener

                # Enviar status inicial para forzar la apertura del socket
                try:
                    listener.status()
                except Exception:
                    pass

                while self._listening and not self._push_reconnect_requested.is_set():
                    try:
                        data = listener.receive()
                        if isinstance(data, dict) and ("Error" in data or data.get("Err")):
                            break  # TinyTuya usually returns errors instead of raising.
                        if self._status_dps(data):
                            dps = data["dps"]
                            self.hass.loop.call_soon_threadsafe(self._apply_push_dps, dps)
                    except Exception as err:
                        if self._listening:
                            _LOGGER.debug("Push listener error for %s: %s", self.device_id, err)
                            break  # Reconstruir socket
            except Exception as err:
                _LOGGER.debug("Push listener connect error for %s: %s", self.device_id, err)
            finally:
                if listener:
                    try:
                        listener.close()
                    except Exception:
                        pass
                if self._push_tuya is listener:
                    self._push_tuya = None

            # Do not busy-loop when a device is booting after a power outage.
            # A requested configuration reconnect can proceed immediately.
            if self._listening and not self._push_reconnect_requested.is_set():
                time.sleep(2)
