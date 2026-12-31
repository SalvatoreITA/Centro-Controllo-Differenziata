"""Centro Controllo Raccolta Differenziata — DomHouse.it.

Custom component che sostituisce il package YAML: calendario dei rifiuti
(più rifiuti per giorno, settimane pari/dispari, eccezioni) configurabile da
UI, sensori e calendario pronti, promemoria con conferma "Fatto" e ripetizioni.
"""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.storage import Store

from .const import (
    DOMAIN,
    PLATFORMS,
    SERVICE_MARK_DONE,
    SERVICE_SEND_REMINDER,
    STORAGE_VERSION,
)
from .coordinator import DifferenziataCoordinator

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

SERVICE_SCHEMA = vol.Schema({vol.Optional("entry_id"): cv.string})
DONE_SCHEMA = vol.Schema(
    {vol.Optional("entry_id"): cv.string, vol.Optional("fatto", default=True): cv.boolean}
)


def _targets(hass: HomeAssistant, entry_id: str | None) -> list[DifferenziataCoordinator]:
    return [c for eid, c in hass.data.get(DOMAIN, {}).items() if entry_id in (None, eid)]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Servizi registrati una sola volta (valgono per tutti i calendari)."""

    async def _send_reminder(call: ServiceCall) -> None:
        for coordinator in _targets(hass, call.data.get("entry_id")):
            await coordinator.async_fire_reminder(manual=True)

    async def _mark_done(call: ServiceCall) -> None:
        for coordinator in _targets(hass, call.data.get("entry_id")):
            await coordinator.async_set_done(call.data["fatto"])

    hass.services.async_register(DOMAIN, SERVICE_SEND_REMINDER, _send_reminder, schema=SERVICE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_MARK_DONE, _mark_done, schema=DONE_SCHEMA)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coordinator = DifferenziataCoordinator(hass, entry)
    await coordinator.async_setup()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Calendario/eccezioni cambiati da 'Configura': ricalcolo senza ricaricare."""
    coordinator: DifferenziataCoordinator = hass.data[DOMAIN][entry.entry_id]
    coordinator.async_options_updated()


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        coordinator: DifferenziataCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
        coordinator.async_shutdown_listeners()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Elimina il file di Store quando il calendario viene rimosso."""
    await Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}").async_remove()
