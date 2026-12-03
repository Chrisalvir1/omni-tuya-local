from __future__ import annotations

from homeassistant.components.cover import (
    ATTR_POSITION,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .coordinator import OmniTuyaLocalCoordinator
from .entity import OmniTuyaEntity

_DPS_CONTROL = "1"     # open / close / stop
_DPS_PERCENT = "3"     # posición 0-100


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities) -> None:
    coordinator: OmniTuyaLocalCoordinator = hass.data[DOMAIN][entry.entry_id]
    _known_unique_ids: set[str] = set()

    async def add_new_entities() -> None:
        entities = []
        for config in coordinator.store.all().values():
            if config.get("domain") != "cover":
                continue
            uid = f"{DOMAIN}_{config['device_id']}"
            if uid not in _known_unique_ids:
                _known_unique_ids.add(uid)
                entities.append(OmniTuyaCover(coordinator, config))
        if entities:
            async_add_entities(entities)

    coordinator.register_entity_refresh_callback(add_new_entities)
    await add_new_entities()


class OmniTuyaCover(OmniTuyaEntity, CoverEntity):
    def _control(self):
        return self.product_dp(("control", "control_1"), "1")

    def _position(self):
        return self.product_dp(("percent_state",), "3")

    def _target(self):
        return self.product_dp(("percent_control",), "3")

    @property
    def supported_features(self) -> CoverEntityFeature:
        features = CoverEntityFeature(0)
        options = self.product_values(self._control()).get("range", [])
        for option, feature in (("open", CoverEntityFeature.OPEN), ("close", CoverEntityFeature.CLOSE),
                                ("stop", CoverEntityFeature.STOP)):
            if option in options:
                features |= feature
        if self._target():
            features |= CoverEntityFeature.SET_POSITION
        return features

    @property
    def current_cover_position(self) -> int | None:
        value = self.product_number(self._position())
        return round(value) if value is not None and 0 <= value <= 100 else None

    @property
    def is_closed(self) -> bool | None:
        value = self.current_cover_position
        return value == 0 if value is not None else None

    @property
    def is_opening(self) -> bool | None:
        dp = self.product_dp(("work_state",))
        value = self.dps(dp) if dp else None
        return value == "opening" if value in ("opening", "closing", "stopped") else None

    @property
    def is_closing(self) -> bool | None:
        dp = self.product_dp(("work_state",))
        value = self.dps(dp) if dp else None
        return value == "closing" if value in ("opening", "closing", "stopped") else None

    async def _send(self, value: str) -> None:
        from homeassistant.exceptions import HomeAssistantError
        dp = self._control()
        if value not in self.product_values(dp).get("range", []):
            raise HomeAssistantError("Unsupported Tuya cover command")
        await self.coordinator.async_set_value(self.device_id, self.require_product_write(dp), value)

    async def async_open_cover(self, **kwargs) -> None:
        await self._send("open")

    async def async_close_cover(self, **kwargs) -> None:
        await self._send("close")

    async def async_stop_cover(self, **kwargs) -> None:
        await self._send("stop")

    async def async_set_cover_position(self, **kwargs) -> None:
        from homeassistant.exceptions import HomeAssistantError
        position = kwargs[ATTR_POSITION]
        if not 0 <= position <= 100:
            raise HomeAssistantError("Cover position must be within 0–100")
        await self.coordinator.async_set_value(
            self.device_id, self.require_product_write(self._target()), self.encode_product_number(self._target(), position),
        )
