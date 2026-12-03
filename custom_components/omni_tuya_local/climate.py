from __future__ import annotations

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
    HVACAction,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PRECISION_WHOLE, UnitOfTemperature
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .coordinator import OmniTuyaLocalCoordinator
from .entity import OmniTuyaEntity

# DPS convencionales Tuya para clima
_DPS_POWER = "1"
_DPS_MODE = "2"
_DPS_TEMP_CURRENT = "3"
_DPS_TEMP_TARGET = "4"
_DPS_FAN_SPEED = "5"
_DPS_PRESET = "8"

_TUYA_TO_HA_MODE = {
    "heat": HVACMode.HEAT,
    "cool": HVACMode.COOL,
    "auto": HVACMode.AUTO,
    "fan_only": HVACMode.FAN_ONLY,
    "dry": HVACMode.DRY,
}
_TUYA_TO_HA_MODE.update({"cold": HVACMode.COOL, "hot": HVACMode.HEAT,
                         "wind": HVACMode.FAN_ONLY, "wet": HVACMode.DRY})
_HA_TO_TUYA_MODE = {v: k for k, v in _TUYA_TO_HA_MODE.items()}


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities) -> None:
    coordinator: OmniTuyaLocalCoordinator = hass.data[DOMAIN][entry.entry_id]
    _known_unique_ids: set[str] = set()

    async def add_new_entities() -> None:
        entities = []
        for config in coordinator.store.all().values():
            if config.get("domain") != "climate":
                continue
            uid = f"{DOMAIN}_{config['device_id']}"
            if uid not in _known_unique_ids:
                _known_unique_ids.add(uid)
                entities.append(OmniTuyaClimate(coordinator, config))
        if entities:
            async_add_entities(entities)

    coordinator.register_entity_refresh_callback(add_new_entities)
    await add_new_entities()


class OmniTuyaClimate(OmniTuyaEntity, ClimateEntity):
    if hasattr(ClimateEntity, "native_temperature_unit"):
        _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    else:
        _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_precision = PRECISION_WHOLE
    _attr_hvac_modes = [
        HVACMode.OFF,
        HVACMode.HEAT,
        HVACMode.COOL,
        HVACMode.AUTO,
        HVACMode.FAN_ONLY,
        HVACMode.DRY,
    ]
    _attr_fan_modes = ["auto", "low", "medium", "high"]
    _attr_preset_modes = ["none", "eco", "sleep", "boost", "away"]

    def __init__(self, coordinator: OmniTuyaLocalCoordinator, config: dict) -> None:
        super().__init__(coordinator, config, "1")
        self._power = self.product_dp(("switch",), "1")
        self._mode = self.product_dp(("mode",), "2")
        self._current = self.product_dp(("temp_current",), "3")
        self._target = self.product_dp(("temp_set",), "4")
        self._fan = self.product_dp(("fan_speed_enum", "windspeed"), "5")
        self._preset = self.product_dp(("preset",), "8")
        self._swing = self.product_dp(("switch_vertical",))
        self._status = self.product_dp(("work_status",))
        self._mode_commands = {
            _TUYA_TO_HA_MODE[item]: item
            for item in self.product_values(self._mode).get("range", [])
            if item in _TUYA_TO_HA_MODE
        }
        self._attr_hvac_modes = [HVACMode.OFF, *self._mode_commands]
        self._attr_fan_modes = self.product_values(self._fan).get("range", [])
        self._attr_preset_modes = self.product_values(self._preset).get("range", [])
        values = self.product_values(self._target)
        scale = values.get("scale", 0)
        for field, attr in (("min", "_attr_min_temp"), ("max", "_attr_max_temp"),
                            ("step", "_attr_target_temperature_step")):
            if type(values.get(field)) in (int, float):
                setattr(self, attr, values[field] / 10 ** scale)

    @property
    def supported_features(self) -> ClimateEntityFeature:
        features = ClimateEntityFeature(0)
        for dp, feature in (
            (self._target, ClimateEntityFeature.TARGET_TEMPERATURE),
            (self._fan, ClimateEntityFeature.FAN_MODE),
            (self._preset, ClimateEntityFeature.PRESET_MODE),
            (self._swing, ClimateEntityFeature.SWING_MODE),
        ):
            if dp and not any(function.get("read_only") and str(function.get("dp_id")) == dp
                              for function in self.config.get("tuya_functions") or []):
                features |= feature
        return features

    @property
    def hvac_mode(self) -> HVACMode | None:
        if self._power and self.dps(self._power) is False:
            return HVACMode.OFF
        return _TUYA_TO_HA_MODE.get(self.dps(self._mode)) if self._mode else None

    @property
    def hvac_action(self) -> HVACAction | None:
        return {"heating": HVACAction.HEATING, "cooling": HVACAction.COOLING,
                "ventilation": HVACAction.FAN, "off": HVACAction.OFF}.get(
                    self.dps(self._status)) if self._status else None

    @property
    def native_current_temperature(self) -> float | None:
        return self.product_number(self._current)

    @property
    def native_target_temperature(self) -> float | None:
        return self.product_number(self._target)

    @property
    def fan_mode(self) -> str | None:
        return self.dps(self._fan) if self._fan else None

    @property
    def preset_mode(self) -> str | None:
        return self.dps(self._preset) if self._preset else None

    @property
    def swing_modes(self) -> list[str] | None:
        return ["off", "on"] if self._swing else None

    @property
    def swing_mode(self) -> str | None:
        value = self.dps(self._swing) if self._swing else None
        return ("on" if value else "off") if isinstance(value, bool) else None

    async def async_set_temperature(self, **kwargs) -> None:
        if "temperature" in kwargs:
            dp = self.require_product_write(self._target)
            raw = self.encode_product_number(self._target, kwargs["temperature"])
            await self.coordinator.async_set_value(self.device_id, dp, raw)

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        from homeassistant.exceptions import HomeAssistantError
        power = self.require_product_write(self._power)
        if hvac_mode == HVACMode.OFF:
            await self.coordinator.async_set_status(self.device_id, False, power)
            return
        if hvac_mode not in self._mode_commands:
            raise HomeAssistantError("Unsupported Tuya HVAC mode")
        await self.coordinator.async_set_values(self.device_id, {
            power: True, self.require_product_write(self._mode): self._mode_commands[hvac_mode],
        })

    async def _set_option(self, dp: str | None, value: str) -> None:
        from homeassistant.exceptions import HomeAssistantError
        if value not in self.product_values(dp).get("range", []):
            raise HomeAssistantError("Unsupported Tuya option")
        await self.coordinator.async_set_value(self.device_id, self.require_product_write(dp), value)

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        await self._set_option(self._fan, fan_mode)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        await self._set_option(self._preset, preset_mode)

    async def async_set_swing_mode(self, swing_mode: str) -> None:
        from homeassistant.exceptions import HomeAssistantError
        if swing_mode not in ("off", "on"):
            raise HomeAssistantError("Unsupported swing mode")
        await self.coordinator.async_set_status(
            self.device_id, swing_mode == "on", self.require_product_write(self._swing),
        )
