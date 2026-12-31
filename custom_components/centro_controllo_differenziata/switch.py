"""Switch: canali di notifica (Push / Alexa / Google) e conferma "Portati fuori"."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, KEY_DONE, KEY_NOTIFY_ALEXA, KEY_NOTIFY_GOOGLE, KEY_NOTIFY_PUSH
from .entity import DifferenziataEntity

_ICONS = {
    KEY_NOTIFY_PUSH: "mdi:cellphone-message",
    KEY_NOTIFY_ALEXA: "mdi:speaker",
    KEY_NOTIFY_GOOGLE: "mdi:google-assistant",
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SwitchEntity] = [DifferenziataSwitch(coordinator, key) for key in _ICONS]
    entities.append(DifferenziataDoneSwitch(coordinator))
    async_add_entities(entities)


class DifferenziataSwitch(DifferenziataEntity, SwitchEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key, "switch")
        self._attr_icon = _ICONS[key]

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.settings[self._key])

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_setting(self._key, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_setting(self._key, False)


class DifferenziataDoneSwitch(DifferenziataEntity, SwitchEntity):
    """On = rifiuti del prossimo ritiro già portati fuori (si azzera da solo)."""

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, KEY_DONE, "switch")

    @property
    def is_on(self) -> bool:
        return self.coordinator.is_done

    @property
    def icon(self) -> str:
        return "mdi:check-circle" if self.is_on else "mdi:check-circle-outline"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"data_ritiro": self.coordinator.target_date().isoformat()}

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_done(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_done(False)
