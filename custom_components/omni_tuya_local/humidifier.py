from __future__ import annotations

from homeassistant.components.humidifier import HumidifierDeviceClass, HumidifierEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .coordinator import OmniTuyaLocalCoordinator
from .entity import OmniTuyaEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities) -> None:
    coordinator: OmniTuyaLocalCoordinator = hass.data[DOMAIN][entry.entry_id]
    _known_unique_ids: set[str] = set()

    async def add_new_entities() -> None:
        entities = []
        for config in coordinator.store.all().values():
            if config.get("domain") != "humidifier":
                continue
            uid = f"{DOMAIN}_{config['device_id']}"
            if uid not in _known_unique_ids:
                _known_unique_ids.add(uid)
                entities.append(OmniTuyaHumidifier(coordinator, config))
        if entities:
            async_add_entities(entities)

    coordinator.register_entity_refresh_callback(add_new_entities)
    await add_new_entities()


class OmniTuyaHumidifier(OmniTuyaEntity, HumidifierEntity):
    _attr_min_humidity = 30
    _attr_max_humidity = 80

    def __init__(self, coordinator: OmniTuyaLocalCoordinator, config: dict) -> None:
        super().__init__(coordinator, config, "1")
        self._power = self.product_dp(("switch",), "1")
        self._target = self.product_dp(("humidity_set",), "2")
        limits = self.product_values(self._target)
        scale = limits.get("scale", 0)
        if "min" in limits:
            self._attr_min_humidity = limits["min"] / 10 ** scale
        if "max" in limits:
            self._attr_max_humidity = limits["max"] / 10 ** scale
        device_type = (config.get("device_type") or "").lower()
        if device_type == "dehumidifier":
            self._attr_device_class = HumidifierDeviceClass.DEHUMIDIFIER
        else:
            self._attr_device_class = HumidifierDeviceClass.HUMIDIFIER

    @property
    def name(self) -> str:
        return self.config.get("name") or self.device_id

    @property
    def is_on(self) -> bool | None:
        value = self.dps(self._power) if self._power else None
        if value is None:
            return None
        return value is True or value == "on"

    @property
    def target_humidity(self) -> int | None:
        value = self.product_number(self._target)
        if value is None:
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.async_set_status(self.device_id, True, self.require_product_write(self._power))

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.async_set_status(self.device_id, False, self.require_product_write(self._power))

    async def async_set_humidity(self, humidity: int) -> None:
        await self.coordinator.async_set_value(self.device_id, self.require_product_write(self._target), self.encode_product_number(self._target, humidity))
