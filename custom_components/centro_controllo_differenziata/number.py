"""Number: ripetizione del promemoria finché non si conferma."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    KEY_REPEAT_EVERY,
    KEY_REPEAT_MAX,
    REPEAT_EVERY_MAX,
    REPEAT_EVERY_MIN,
    REPEAT_MAX_MAX,
    REPEAT_MAX_MIN,
)
from .entity import DifferenziataEntity

_CFG = {
    KEY_REPEAT_EVERY: (REPEAT_EVERY_MIN, REPEAT_EVERY_MAX, 5, UnitOfTime.MINUTES, "mdi:timer-refresh-outline"),
    KEY_REPEAT_MAX: (REPEAT_MAX_MIN, REPEAT_MAX_MAX, 1, None, "mdi:repeat"),
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(DifferenziataNumber(coordinator, key) for key in _CFG)


class DifferenziataNumber(DifferenziataEntity, NumberEntity):
    _attr_mode = NumberMode.SLIDER
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key, "number")
        lo, hi, step, unit, icon = _CFG[key]
        self._attr_native_min_value = lo
        self._attr_native_max_value = hi
        self._attr_native_step = step
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = icon

    @property
    def native_value(self) -> float:
        return float(self.coordinator.settings[self._key])

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_set_setting(self._key, int(value))
