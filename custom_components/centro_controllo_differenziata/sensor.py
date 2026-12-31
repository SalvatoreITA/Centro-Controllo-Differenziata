"""Sensori: rifiuti di oggi, di domani e prossimo ritiro (con la settimana per la card)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, KEY_MODE, KEY_NEXT, KEY_TAKE_OUT, KEY_TIME, KEY_TODAY, KEY_TOMORROW, VERSION
from .entity import DifferenziataEntity

# "promemoria" = ritiro a cui si riferisce il promemoria di oggi
# (domani con "sera prima", oggi con "giorno stesso")
_FIELD = {KEY_TODAY: "oggi", KEY_TOMORROW: "domani", KEY_NEXT: "prossimo", KEY_TAKE_OUT: "promemoria"}
_ICONS = {
    KEY_TODAY: "mdi:recycle",
    KEY_TOMORROW: "mdi:calendar-arrow-right",
    KEY_NEXT: "mdi:truck",
    KEY_TAKE_OUT: "mdi:delete-variant",
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(DifferenziataSensor(coordinator, key) for key in _FIELD)


class DifferenziataSensor(DifferenziataEntity, SensorEntity):
    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key, "sensor")
        self._attr_icon = _ICONS[key]

    def _desc(self) -> dict[str, Any]:
        return (self.coordinator.data or {}).get(_FIELD[self._key], {}) or {}

    @property
    def native_value(self) -> str | None:
        return self._desc().get("testo")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        desc = self._desc()
        attrs: dict[str, Any] = {
            "giorno": desc.get("giorno"),
            "data": desc.get("data"),
            "rifiuti": desc.get("rifiuti"),
            "frase": desc.get("frase"),
            "icone": [d["icon"] for d in desc.get("dettagli", [])],
            "colori": [d["color"] for d in desc.get("dettagli", [])],
            "ritiro": desc.get("ritiro"),
        }
        if self._key == KEY_TAKE_OUT:
            data = self.coordinator.data or {}
            attrs.update(
                {
                    "giorno_ritiro": attrs.pop("giorno"),
                    "data_ritiro": attrs.pop("data"),
                    "quando": "Stasera" if self.coordinator.evening_mode else "Oggi",
                    "portati_fuori": data.get("portati_fuori"),
                    "da_esporre": data.get("da_esporre"),
                }
            )
        if self._key == KEY_NEXT:
            data = self.coordinator.data or {}
            last = self.coordinator.last_reminder
            # Tutto quello che serve alla card DomHouse in un solo sensore
            attrs.update(
                {
                    "giorni_mancanti": desc.get("giorni_mancanti"),
                    "settimana": [
                        {
                            "data": d["data"],
                            "giorno": d["giorno"],
                            "data_ritiro": d.get("data_ritiro"),
                            "giorno_ritiro": d.get("giorno_ritiro"),
                            "rifiuti": [
                                {"label": i["label"], "icon": i["icon"], "color": i["color"]}
                                for i in d["dettagli"]
                            ],
                        }
                        for d in data.get("settimana", [])
                    ],
                    # prossimo giorno in cui portare fuori i bidoni (sfalsato con "sera prima")
                    "esposizione": {
                        k: (data.get("esposizione") or {}).get(k)
                        for k in ("data", "giorno", "data_ritiro", "giorno_ritiro", "testo", "giorni_mancanti")
                    },
                    "numero_settimana": data.get("numero_settimana"),
                    "settimana_pari": data.get("settimana_pari"),
                    "da_esporre": data.get("da_esporre"),
                    "portati_fuori": data.get("portati_fuori"),
                    "data_promemoria": data.get("promemoria", {}).get("data"),
                    "testo_promemoria": data.get("promemoria", {}).get("testo"),
                    "modalita": self.coordinator.settings.get(KEY_MODE),
                    "orario_notifica": self.coordinator.settings.get(KEY_TIME),
                    "ultimo_promemoria": last.isoformat() if last else None,
                    "versione": VERSION,
                }
            )
        return attrs
