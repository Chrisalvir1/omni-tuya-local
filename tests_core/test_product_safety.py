"""Regressions for audited product metadata and service disclosure."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from homeassistant.core import HomeAssistant, Context
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from custom_components.omni_tuya_local import _public_device
from custom_components.omni_tuya_local.climate import OmniTuyaClimate
from custom_components.omni_tuya_local.cover import OmniTuyaCover
from custom_components.omni_tuya_local.lock import OmniTuyaLock


def coordinator(values):
    return SimpleNamespace(dps_value=lambda device, dp: values.get(str(dp)),
                           async_set_value=AsyncMock(), async_set_values=AsyncMock())


def test_public_response_excludes_credentials_and_nested_raw():
    result = _public_device({"device_id": "a", "local_key": "secret", "raw": {"key": "secret"},
                             "gateway_local_key": "secret", "host": "192.168.1.2"})
    assert result == {"device_id": "a", "host": "192.168.1.2"}


def test_unknown_lock_is_not_reported_locked_and_cannot_be_operated():
    coord = coordinator({"1": "unknown"})
    lock = OmniTuyaLock(coord, {"device_id": "a"})
    assert lock.is_locked is None
    with pytest.raises(HomeAssistantError):
        asyncio.run(lock.async_unlock())
    coord.async_set_value.assert_not_called()


def test_scaled_negative_temperature_and_cold_start_write_use_schema():
    coord = coordinator({"13": -35})
    entity = OmniTuyaClimate(coord, {"device_id": "a", "tuya_functions": [
        {"code": "temp_current", "dp_id": 13, "values": {"scale": 1}},
        {"code": "temp_set", "dp_id": 14, "values": {"scale": 1, "min": 100, "max": 300}},
    ]})
    assert entity.native_current_temperature == -3.5
    assert entity.native_target_temperature is None
    asyncio.run(entity.async_set_temperature(temperature=22.5))
    coord.async_set_value.assert_awaited_once_with("a", 14, 225)


def test_invalid_cover_position_and_command_do_not_imply_motion():
    entity = OmniTuyaCover(coordinator({"11": "open", "12": 150}),
                          {"device_id": "a", "tuya_functions": [
                              {"code": "control", "dp_id": 11, "values": {"range": ["open", "close"]}},
                              {"code": "percent_state", "dp_id": 12},
                          ]})
    assert entity.current_cover_position is None
    assert entity.is_opening is None


@pytest.mark.asyncio
async def test_configuration_service_rejects_non_admin():
    from homeassistant.helpers.service import async_register_admin_service

    hass = HomeAssistant("/tmp/omni-admin-test")
    hass.auth = SimpleNamespace(async_get_user=AsyncMock(return_value=SimpleNamespace(is_admin=False)))
    handler = AsyncMock()
    async_register_admin_service(hass, "omni_audit", "change", handler)
    with pytest.raises(Unauthorized):
        await hass.services.async_call("omni_audit", "change", {}, blocking=True,
                                       context=Context(user_id="regular-user"))
    handler.assert_not_awaited()
    await hass.async_stop()


@pytest.mark.asyncio
async def test_camera_recovers_source_on_existing_worker():
    from custom_components.omni_tuya_local.camera import OmniTuyaCamera
    camera = object.__new__(OmniTuyaCamera)
    camera.stream = SimpleNamespace(update_source=Mock())
    camera.stream_source = AsyncMock(return_value="rtsps://test.invalid/fresh")
    camera.async_write_ha_state = Mock()
    await camera._renew_stream()
    camera.stream.update_source.assert_called_once_with("rtsps://test.invalid/fresh")


@pytest.mark.asyncio
async def test_unreachable_poll_skips_updatedps():
    from custom_components.omni_tuya_local.device import OmniTuyaDevice
    hass = SimpleNamespace(async_add_executor_job=AsyncMock(side_effect=lambda fn: fn()))
    device = OmniTuyaDevice(hass, {"device_id": "a", "host": "192.168.1.2"})
    client = Mock()
    client.status.return_value = {"Err": "905"}
    device._tuya = client
    assert await device._read_status(8) is None
    client.updatedps.assert_not_called()


@pytest.mark.asyncio
async def test_camera_retries_failed_renewal_without_another_callback():
    from unittest.mock import patch
    from custom_components.omni_tuya_local.camera import OmniTuyaCamera
    camera = object.__new__(OmniTuyaCamera)
    camera.stream = SimpleNamespace(available=False, update_source=Mock())
    camera.stream_source = AsyncMock(side_effect=[None, "rtsp://test.invalid/new"])
    camera.async_write_ha_state = Mock()
    camera.config = {"device_id": "test"}
    sleeps = 0
    async def tick(delay):
        nonlocal sleeps
        assert delay == (5, 10)[sleeps]
        sleeps += 1
        if sleeps == 2:
            camera.stream.available = True
    with patch('custom_components.omni_tuya_local.camera.asyncio.sleep', side_effect=tick):
        await camera._recover_stream()
    assert camera.stream_source.await_count == 2
    camera.stream.update_source.assert_called_once_with("rtsp://test.invalid/new")


@pytest.mark.asyncio
async def test_discovery_solicits_real_interfaces_and_closes_sender():
    from unittest.mock import patch
    from custom_components.omni_tuya_local.discovery import async_request_discovery
    hass = SimpleNamespace(async_add_executor_job=AsyncMock(side_effect=lambda fn: fn()))
    sock = Mock()
    def send(interfaces):
        assert interfaces == {"192.168.110.10": {"broadcast": "192.168.110.255"}}
        interfaces['192.168.110.10']['socket'] = sock
    adapters = [{"enabled": True, "ipv4": [{"address": "192.168.110.10", "network_prefix": 24}]}]
    with patch('homeassistant.components.network.async_get_adapters', AsyncMock(return_value=adapters)), patch('tinytuya.scanner.send_discovery_request', side_effect=send):
        await async_request_discovery(hass)
    sock.close.assert_called_once()
