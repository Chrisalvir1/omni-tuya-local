from __future__ import annotations

from homeassistant.components.lock import LockEntity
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
            if config.get("domain") != "lock":
                continue
            uid = f"{DOMAIN}_{config['device_id']}"
            if uid not in _known_unique_ids:
                _known_unique_ids.add(uid)
                entities.append(OmniTuyaLock(coordinator, config))
        if entities:
            async_add_entities(entities)

    coordinator.register_entity_refresh_callback(add_new_entities)
    await add_new_entities()


class OmniTuyaLock(OmniTuyaEntity, LockEntity):
    @property
    def is_locked(self) -> bool | None:
        dp = self.product_dp(("closed_opened", "lock_state"), "1")
        value = self.dps(dp) if dp else None
        if value in ("locked", "closed"):
            return True
        if value in ("unlocked", "opened", "open"):
            return False
        mapping = (self.config.get("dps_map") or {}).get(dp, {})
        if "locked_value" in mapping and type(value) is type(mapping["locked_value"]):
            return value == mapping["locked_value"]
        return None

    async def _set_lock(self, locked: bool) -> None:
        dp = self.product_dp(("lock_control",), "1")
        mapping = (self.config.get("dps_map") or {}).get(dp, {})
        key = "locked_value" if locked else "unlocked_value"
        if key not in mapping:
            from homeassistant.exceptions import HomeAssistantError
            raise HomeAssistantError("Configure verified lock command values before operating this lock")
        await self.coordinator.async_set_value(self.device_id, self.require_product_write(dp), mapping[key])

    async def async_lock(self, **kwargs) -> None:
        await self._set_lock(True)

    async def async_unlock(self, **kwargs) -> None:
        await self._set_lock(False)
