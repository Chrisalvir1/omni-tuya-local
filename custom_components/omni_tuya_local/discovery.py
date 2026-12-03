from __future__ import annotations

import asyncio
import logging
import socket
from ipaddress import IPv4Interface
from typing import Any

from homeassistant.core import HomeAssistant

from .models import TuyaDeviceConfig, normalize_lan_ipv4

_LOGGER = logging.getLogger(__name__)


def _mac_token(value: Any) -> str:
    """Normalize a MAC without importing cloud functionality into LAN scan."""
    token = "".join(char for char in str(value or "").lower() if char in "0123456789abcdef")
    return token if len(token) == 12 else ""


async def _async_scan_hosts(hass: HomeAssistant) -> set[str]:
    """Enumerate small enabled LANs using their actual prefixes."""
    from homeassistant.components.network import async_get_adapters

    hosts: set[str] = set()
    for adapter in await async_get_adapters(hass):
        if not adapter["enabled"]:
            continue
        for address in adapter["ipv4"]:
            if not normalize_lan_ipv4(address["address"]):
                continue
            interface = IPv4Interface((address["address"], address["network_prefix"]))
            if interface.network.num_addresses > 1024:
                continue  # On large networks, use UDP announcements and known endpoints.
            hosts.update(str(host) for host in interface.network.hosts() if host != interface.ip)
    return hosts


async def async_request_discovery(hass: HomeAssistant) -> None:
    """Solicit 3.5 announcements without rebinding the persistent UDP ports."""
    from homeassistant.components.network import async_get_adapters
    from tinytuya.scanner import send_discovery_request

    interfaces = {}
    for adapter in await async_get_adapters(hass):
        if not adapter["enabled"]:
            continue
        for address in adapter["ipv4"]:
            if not normalize_lan_ipv4(address["address"]):
                continue
            interface = IPv4Interface((address["address"], address["network_prefix"]))
            interfaces[str(interface.ip)] = {"broadcast": str(interface.network.broadcast_address)}
    if not interfaces:
        return

    def send() -> None:
        try:
            send_discovery_request(interfaces)
        finally:
            for interface in interfaces.values():
                if sock := interface.get("socket"):
                    sock.close()
    try:
        await hass.async_add_executor_job(send)
    except Exception:
        _LOGGER.warning("Could not send Tuya discovery request")


async def async_scan_network(
    hass: HomeAssistant,
    registry_devices: list[dict[str, Any]] | None = None,
    full_subnet_scan: bool = True,
    *,
    retry_device_ids: set[str] | None = None,
) -> list[dict[str, Any]]:
    registry_devices = registry_devices or []
    found_devices: dict[str, dict[str, Any]] = {}

    # The integration keeps a long-lived listener on Tuya's broadcast ports.
    # TinyTuya's ``deviceScan`` opens those same ports without SO_REUSEADDR,
    # so running it while the listener is active raises ``Address in use``.
    # More importantly, that exception used to abort the recovery path just
    # when a device had returned from a reboot.  The persistent listener will
    # update an announced device immediately; this fallback scan is only for
    # installations where the listener could not be started.
    listener_active = bool(
        hass.data.get("omni_tuya_local", {}).get("_lan_udp_transports")
    )

    def _udp_listen() -> dict[str, bool]:
        seen: dict[str, bool] = {}
        client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            client.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            client.bind(("", 6667))
            client.settimeout(2)
            import time
            started = time.time()
            while time.time() - started < 5:
                try:
                    _, addr = client.recvfrom(1024)
                    seen[addr[0]] = True
                except Exception:
                    if time.time() - started > 5:
                        break
        finally:
            client.close()
        return seen

    udp_data = (
        {}
        if listener_active
        else await hass.async_add_executor_job(_udp_listen)
    )

    def _tinytuya_scan() -> dict:
        import tinytuya
        return tinytuya.deviceScan(False, 5) or {}

    if not listener_active:
        try:
            scanned = await hass.async_add_executor_job(_tinytuya_scan)
            for ip, info in scanned.items():
                real_id = info.get("id") or info.get("gwId")
                if real_id:
                    found_devices[ip] = {
                        "host": ip,
                        "ip": ip,
                        "device_id": real_id,
                        "name": f"Tuya {real_id[:5]}",
                        "version": str(info["ver"]) if info.get("ver") else "",
                        "mac": info.get("mac") or info.get("mac_address") or "",
                    }
        except Exception as err:
            _LOGGER.warning("TinyTuya scan failed: %s", err)
    else:
        await async_request_discovery(hass)
        _LOGGER.debug(
            "Skipping TinyTuya scan because Omni Tuya owns UDP ports 6666/6667"
        )

    needs_identification = [
        device
        for device in registry_devices
        if not (model := TuyaDeviceConfig.from_dict(device)).is_sub_device
        and model.local_key
        and (not model.has_host or model.device_id in (retry_device_ids or ()))
    ]
    ips_to_check = set(udp_data.keys())
    ips_to_check.update(
        host
        for device in registry_devices
        if (host := normalize_lan_ipv4(device.get("host") or device.get("ip")))
    )
    if full_subnet_scan and (not found_devices or needs_identification):
        ips_to_check.update(await _async_scan_hosts(hass))

    semaphore = asyncio.Semaphore(50)

    async def _check(ip: str | None) -> None:
        if not ip or ip in found_devices:
            return
        async with semaphore:
            try:
                reader, writer = await asyncio.wait_for(asyncio.open_connection(ip, 6668), 0.5)
                writer.close()
                await writer.wait_closed()
                del reader
                found_devices[ip] = {
                    "host": ip,
                    "ip": ip,
                    "device_id": f"unknown_{ip.replace('.', '_')}",
                    "name": f"Tuya device at {ip}",
                }
            except Exception:
                return

    await asyncio.gather(*(_check(ip) for ip in ips_to_check))

    # A port-6668 handshake only proves a Tuya service is listening; it does
    # not identify which inventory record owns that IP. Authenticate candidates
    # for missing or failed addresses before associating them with saved devices.
    if needs_identification:
        healthy_hosts = {
            model.effective_host
            for device in registry_devices
            if device not in needs_identification
            and (model := TuyaDeviceConfig.from_dict(device)).has_host
        }
        candidates = [
            ip for ip, device in found_devices.items()
            if ip not in healthy_hosts and str(device.get("device_id", "")).startswith("unknown_")
        ]

        def _identify(ip: str) -> dict[str, Any] | None:
            import tinytuya

            for known in needs_identification:
                try:
                    model = TuyaDeviceConfig.from_dict(known)
                    dev_id = model.lan_device_id
                    local_key = model.local_key
                    if not dev_id or not local_key:
                        continue
                    client = tinytuya.Device(
                        dev_id=dev_id,
                        address=ip,
                        local_key=local_key,
                        version=float(model.version or 3.3),
                    )
                    client.set_socketPersistent(False)
                    client.set_socketTimeout(1)
                    client.set_socketRetryLimit(1)
                    try:
                        response = client.status()
                    finally:
                        client.close()
                    if (
                        isinstance(response, dict)
                        and not response.get("Error")
                        and not response.get("Err")
                        and isinstance(response.get("dps"), dict)
                        and response["dps"]
                    ):
                        return {
                            "host": ip,
                            "ip": ip,
                            "device_id": known.get("device_id") or dev_id,
                            "name": known.get("name") or f"Tuya {dev_id[:5]}",
                            "version": str(model.version or 3.3),
                            "mac": model.mac,
                        }
                except Exception:
                    continue
            return None

        identified = await asyncio.gather(*(
            hass.async_add_executor_job(_identify, ip) for ip in candidates
        ))
        for device in identified:
            if device:
                found_devices[device["host"]] = device

    confirmed_ids = {
        device["device_id"] for device in found_devices.values()
        if not device["device_id"].startswith("unknown_")
    }
    final: list[dict[str, Any]] = []
    for ip, device in found_devices.items():
        match = next(
            (
                known
                for known in registry_devices
                if (
                    device["device_id"] in (known.get("device_id"), known.get("lan_device_id"), known.get("cloud_id"))
                    or (
                        device["device_id"].startswith("unknown_")
                        and not confirmed_ids.intersection(
                            (known.get("device_id"), known.get("lan_device_id"), known.get("cloud_id"))
                        )
                        and ip in (known.get("host"), known.get("ip"))
                    )
                    or (
                        _mac_token(known.get("mac"))
                        and _mac_token(known.get("mac")) == _mac_token(device.get("mac"))
                    )
                )
            ),
            None,
        )
        if match:
            merged = dict(match)
            merged.update({
                "host": ip,
                "ip": ip,
                "synced": True,
            })
            if not device["device_id"].startswith("unknown_"):
                advertised_id = device["device_id"]
                if advertised_id not in (match.get("device_id"), match.get("cloud_id")):
                    merged["lan_device_id"] = advertised_id
                if device.get("version") in {"3.1", "3.2", "3.3", "3.4", "3.5"}:
                    merged["version"] = device["version"]
            if device.get("mac") and not merged.get("mac"):
                merged["mac"] = device["mac"]
            final.append(merged)
        else:
            device["synced"] = False
            final.append(device)
    return final


class TuyaUDPListener(asyncio.DatagramProtocol):
    """Protocolo UDP para escuchar broadcasts de dispositivos Tuya."""

    def __init__(self, callback: Any) -> None:
        self.callback = callback

    def datagram_received(self, data: bytes, addr: tuple[str, int]) -> None:
        import json
        import tinytuya
        try:
            payload = None
            try:
                payload = json.loads(data.decode("utf-8", errors="ignore"))
            except Exception:
                payload = None

            if payload is None:
                try:
                    decrypted = tinytuya.decrypt_udp(data)
                    if decrypted:
                        payload = json.loads(decrypted)
                except Exception:
                    payload = None

            sender_ip = addr[0]
            device_id = None
            version = ""
            dps = None

            if payload is None:
                # 1. Intentar desencriptar con claves locales conocidas por defecto
                known_keys = ["1.j1H3Xd3Sq{93Y}", "UW9}sCU(77KO>PI<"]
                
                # Intentar obtener claves de la store si están disponibles
                try:
                    from .storage import TuyaDeviceStore
                    if hasattr(self, "_hass") and self._hass:
                        store = TuyaDeviceStore(self._hass)
                        for d in store.all().values():
                            k = d.get("local_key")
                            if k and k not in known_keys:
                                known_keys.append(k)
                except Exception:
                    pass

                for key in known_keys:
                    try:
                        dec = tinytuya.decrypt(data, key.encode("utf-8"))
                        if dec:
                            payload = json.loads(dec.decode("utf-8", errors="ignore"))
                            break
                    except Exception:
                        pass

            if payload and isinstance(payload, dict):
                device_id = (
                    payload.get("gwId")
                    or payload.get("id")
                    or payload.get("devId")
                    or payload.get("deviceId")
                )
                sender_ip = payload.get("ip") or sender_ip
                version = payload.get("version") or payload.get("ver") or ""
                dps = payload.get("dps")
                if not dps and isinstance(payload.get("data"), dict) and "dps" in payload["data"]:
                    dps = payload["data"]["dps"]

            if device_id and sender_ip:
                self.callback(device_id, sender_ip, version, dps)
        except Exception as err:
            _LOGGER.debug("Error decoding Tuya UDP broadcast packet: %s", err)


async def async_start_udp_listener(hass: HomeAssistant, callback: Any) -> list[asyncio.BaseTransport]:
    """Iniciar el listener UDP en los puertos 6666, 6667 y 7000 de forma no bloqueante."""
    loop = asyncio.get_running_loop()
    transports = []

    for port in (6666, 6667, 7000):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            except AttributeError:
                pass
            sock.bind(("", port))

            protocol = TuyaUDPListener(callback)
            protocol._hass = hass

            transport, _ = await loop.create_datagram_endpoint(
                lambda: protocol,
                sock=sock,
            )
            transports.append(transport)
            _LOGGER.info("Omni Tuya UDP broadcast listener started on port %s", port)
        except Exception as err:
            _LOGGER.warning("Could not start UDP listener on port %s: %s", port, err)

    if transports:
        await async_request_discovery(hass)
    return transports
