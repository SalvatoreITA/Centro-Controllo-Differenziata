"""Time: orario del promemoria (ex input_datetime.orario_notifica_differenziata)."""

from __future__ import annotations

from datetime import time as dt_time

from homeassistant.components.time import TimeEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import DOMAIN, KEY_TIME
from .entity import DifferenziataEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([DifferenziataTime(coordinator)])


class DifferenziataTime(DifferenziataEntity, TimeEntity):
    _attr_icon = "mdi:clock-outline"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, KEY_TIME, "time")

    @property
    def native_value(self) -> dt_time | None:
        return dt_util.parse_time(str(self.coordinator.settings.get(KEY_TIME)))

    async def async_set_value(self, value: dt_time) -> None:
        await self.coordinator.async_set_setting(KEY_TIME, value.strftime("%H:%M:%S"))
