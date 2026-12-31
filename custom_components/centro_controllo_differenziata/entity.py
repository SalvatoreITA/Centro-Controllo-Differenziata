"""Entità base condivisa."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, ENTITY_PREFIX, MANUFACTURER, MODEL, VERSION
from .coordinator import DifferenziataCoordinator


class DifferenziataEntity(CoordinatorEntity[DifferenziataCoordinator]):
    """Raggruppa tutte le entità sotto un unico device per calendario."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: DifferenziataCoordinator, key: str, platform: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{coordinator.entry_id}_{key}"
        # entity_id prevedibile per card/blueprint: es. sensor.differenziata_casa_rifiuto_oggi
        self.entity_id = f"{platform}.{ENTITY_PREFIX}_{coordinator.slug}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry_id)},
            name=f"Differenziata {coordinator.calendar_name}",
            manufacturer=MANUFACTURER,
            model=MODEL,
            sw_version=VERSION,
            configuration_url="https://www.domhouse.it",
        )
