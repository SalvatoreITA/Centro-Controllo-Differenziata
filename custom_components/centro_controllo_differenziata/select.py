"""Select: modalità promemoria (sera prima del ritiro / mattina stessa)."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, KEY_MODE, MODES
from .entity import DifferenziataEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([DifferenziataModeSelect(hass.data[DOMAIN][entry.entry_id])])


class DifferenziataModeSelect(DifferenziataEntity, SelectEntity):
    _attr_icon = "mdi:weather-night"
    _attr_options = MODES
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, KEY_MODE, "select")

    @property
    def current_option(self) -> str:
        return self.coordinator.settings[KEY_MODE]

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_set_setting(KEY_MODE, option)
