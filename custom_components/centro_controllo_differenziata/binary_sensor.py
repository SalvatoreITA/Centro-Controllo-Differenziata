"""Binary sensor: ritiro oggi / rifiuti da esporre (promemoria non ancora confermato)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, KEY_PICKUP_TODAY, KEY_TO_EXPOSE
from .entity import DifferenziataEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [DifferenziataBinary(coordinator, KEY_PICKUP_TODAY), DifferenziataBinary(coordinator, KEY_TO_EXPOSE)]
    )


class DifferenziataBinary(DifferenziataEntity, BinarySensorEntity):
    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key, "binary_sensor")

    @property
    def is_on(self) -> bool:
        data = self.coordinator.data or {}
        if self._key == KEY_PICKUP_TODAY:
            return bool(data.get("oggi", {}).get("ritiro"))
        return bool(data.get("da_esporre"))

    @property
    def icon(self) -> str:
        if self._key == KEY_PICKUP_TODAY:
            return "mdi:trash-can" if self.is_on else "mdi:trash-can-outline"
        return "mdi:bell-ring" if self.is_on else "mdi:bell-check-outline"

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self._key != KEY_TO_EXPOSE:
            return None
        target = (self.coordinator.data or {}).get("promemoria", {})
        return {"data_ritiro": target.get("data"), "rifiuti": target.get("rifiuti"), "testo": target.get("testo")}
