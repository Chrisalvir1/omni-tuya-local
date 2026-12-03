from __future__ import annotations

import json
import math
import time
from homeassistant.exceptions import HomeAssistantError
from .pet_feeder import function_id

from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DEVICE_TYPES, DOMAIN
from .coordinator import OmniTuyaLocalCoordinator


class OmniTuyaEntity(CoordinatorEntity[OmniTuyaLocalCoordinator]):
    _attr_has_entity_name = True
    _attr_should_poll = False  # el coordinator se encarga del polling

    def __init__(self, coordinator: OmniTuyaLocalCoordinator, config: dict, suffix: str = "") -> None:
        super().__init__(coordinator)
        self._attr_icon: str | None = None
        self.config = config
        self.device_id = config["device_id"]
        self.dps_id = str(suffix or "1")
        unique_suffix = "" if self.dps_id == "1" else f"_{self.dps_id}"
        self._attr_unique_id = f"{DOMAIN}_{self.device_id}{unique_suffix}"

        self._device_info_config = config

    @property
    def device_info(self) -> DeviceInfo:
        config = self.coordinator.get_device_config(self.device_id) or self._device_info_config
        device_type = config.get("device_type") or "generic"
        type_meta = DEVICE_TYPES.get(device_type, DEVICE_TYPES["generic"])
        raw_meta = config.get("raw") if isinstance(config.get("raw"), dict) else {}
        return DeviceInfo(
            identifiers={(DOMAIN, self.device_id)},
            name=config.get("name") or self.device_id,
            manufacturer="Tuya",
            # Preserve Tuya's OEM model when product_name is only a category label.
            model=(
                config.get("model")
                or raw_meta.get("model")
                or config.get("product_name")
                or type_meta.get("label")
                or config.get("domain")
                or "Tuya Local"
            ),
            # sw_version muestra la versión del protocolo LAN en la tarjeta del dispositivo
            sw_version=f"LAN {config.get('version') or '3.3'}",
            # serial_number = device_id para identificación rápida en la UI
            serial_number=self.device_id,
            # configuration_url apunta a la IP local del dispositivo
            configuration_url=(
                f"http://{config.get('host')}"
                if config.get("host")
                else None
            ),
        )

    def product_dp(self, codes: tuple[str, ...], legacy: str | None = None) -> str | None:
        """Resolve product IDs before using explicitly configured legacy mappings."""
        for function in self.config.get("tuya_functions") or []:
            if isinstance(function, dict) and function.get("code") in codes and function_id(function):
                return function_id(function)
        mapping = self.config.get("dps_map") or {}
        for dp_id, info in mapping.items():
            if str(dp_id).isdigit() and isinstance(info, dict) and info.get("code") in codes:
                return str(dp_id)
        if not self.config.get("tuya_functions") and legacy in mapping:
            return legacy
        return None

    def product_values(self, dp_id: str | None) -> dict:
        for function in self.config.get("tuya_functions") or []:
            if function_id(function) == dp_id:
                values = function.get("values") or {}
                if isinstance(values, str):
                    try:
                        values = json.loads(values)
                    except ValueError:
                        return {}
                return values if isinstance(values, dict) else {}
        values = (self.config.get("dps_map") or {}).get(dp_id, {})
        return values if isinstance(values, dict) else {}

    def product_number(self, dp_id: str | None) -> float | None:
        value = self.dps(dp_id) if dp_id else None
        if isinstance(value, bool) or value is None:
            return None
        try:
            number = float(value)
            scale = int(self.product_values(dp_id).get("scale", 0))
        except (TypeError, ValueError, OverflowError):
            return None
        return number / 10 ** scale if math.isfinite(number) and 0 <= scale <= 6 else None

    def encode_product_number(self, dp_id: str | None, value: float) -> int:
        self.require_product_write(dp_id)
        limits = self.product_values(dp_id)
        scale = limits.get("scale", 0)
        if type(scale) is not int or not 0 <= scale <= 6 or not math.isfinite(value):
            raise HomeAssistantError("Invalid Tuya numeric value or scale")
        raw = round(value * 10 ** scale)
        if not limits.get("min", raw) <= raw <= limits.get("max", raw):
            raise HomeAssistantError("Value is outside this Tuya product's range")
        return raw

    def require_product_write(self, dp_id: str | None) -> int:
        if dp_id is None:
            raise HomeAssistantError("This control requires a verified Tuya product profile")
        for function in self.config.get("tuya_functions") or []:
            if function_id(function) == dp_id and function.get("read_only"):
                raise HomeAssistantError("This Tuya datapoint is read-only")
        return int(dp_id)

    @property
    def available(self) -> bool:
        return self.coordinator.is_available(self.device_id)

    @property
    def raw_dps(self) -> dict:
        return (self.coordinator.data or {}).get("dps", {}).get(self.device_id, {})

    def dps(self, dps_id: str | int | None = None):
        return self.coordinator.dps_value(self.device_id, str(dps_id or self.dps_id))

    @property
    def extra_state_attributes(self) -> dict:
        config = self.coordinator.get_device_config(self.device_id) or self.config
        host = config.get("host") or config.get("ip") or ""
        local_key = config.get("local_key", "")
        raw_meta = config.get("raw") if isinstance(config.get("raw"), dict) else {}
        # Ofuscar local_key: mostrar solo los últimos 4 caracteres
        local_key_masked = (
            f"{'*' * max(0, len(local_key) - 4)}{local_key[-4:]}"
            if len(local_key) >= 4
            else "****"
        )
        attrs = {
            "device_id": self.device_id,
            "ip": host,
            "host": host,
            "protocol_version": config.get("version"),
            "product_name": config.get("product_name"),
            "product_id": config.get("product_id"),
            "model": config.get("model") or raw_meta.get("model"),
            "category": config.get("category"),
            "device_type": config.get("device_type"),
            "local_key": local_key_masked,
            "poll_interval": config.get("poll_interval"),
            "raw_dps": self.raw_dps,
            "last_read_age_seconds": (
                round(time.monotonic() - device.last_status_at, 1)
                if (device := getattr(self.coordinator, "devices", {}).get(self.device_id))
                and device.last_status_at else None
            ),
        }
        # Datos de gateway para sub-devices zigbee/BLE
        if config.get("gateway_id"):
            attrs["gateway_id"] = config.get("gateway_id")
            attrs["node_id"] = config.get("node_id")
            attrs["gateway_host"] = config.get("gateway_host")
        return attrs

    @property
    def icon(self) -> str | None:
        attr_icon = getattr(self, "_attr_icon", None)
        if attr_icon is not None:
            return attr_icon
        # Si la entidad tiene device_class (ej. batería, energía, temperatura, movimiento),
        # retornar None para que Home Assistant aplique sus iconos dinámicos de estado.
        if getattr(self, "device_class", None) or getattr(self, "_attr_device_class", None):
            return None
        # Para entidades secundarias o canales (DPS != 1), usar iconos por defecto de la plataforma
        if self.dps_id != "1":
            return None
        device_type = self.config.get("device_type") or "generic"
        return DEVICE_TYPES.get(device_type, DEVICE_TYPES["generic"]).get("icon")

    @property
    def name(self) -> str | None:
        """Nombre amigable de la entidad."""
        if self.dps_id == "1":
            return None
        return f"DPS {self.dps_id}"
