"""Calendar: i ritiri compaiono nel calendario di Home Assistant."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import DAYS, DOMAIN, KEY_CALENDAR, LOOKAHEAD_DAYS
from .entity import DifferenziataEntity
from .schedule import describe


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([DifferenziataCalendar(hass.data[DOMAIN][entry.entry_id])])


def _event(pickup: date, wastes: list[str], colors: dict | None, offset: int) -> CalendarEvent:
    """Evento nel giorno di ESPOSIZIONE: con "sera prima" il giorno prima del ritiro."""
    desc = describe(pickup, wastes, colors)
    day = pickup - timedelta(days=offset)
    when = f"stasera (ritiro {DAYS[pickup.weekday()][1].lower()} {pickup.strftime('%d/%m')})" if offset else "oggi"
    return CalendarEvent(
        start=day,
        end=day + timedelta(days=1),
        summary=f"♻ {desc['testo']}",
        description=f"Portare fuori {when}: {desc['frase']}",
    )


class DifferenziataCalendar(DifferenziataEntity, CalendarEntity):
    _attr_icon = "mdi:calendar-sync"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, KEY_CALENDAR, "calendar")

    @property
    def event(self) -> CalendarEvent | None:
        off = self.coordinator.offset
        nxt = self.coordinator.schedule.next_pickup(dt_util.now().date() + timedelta(days=off), LOOKAHEAD_DAYS)
        return _event(*nxt, self.coordinator.schedule.colors, off) if nxt else None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        start = dt_util.as_local(start_date).date()
        end = dt_util.as_local(end_date).date() + timedelta(days=1)
        # protezione: massimo ~1 anno per richiesta
        end = min(end, start + timedelta(days=400))
        sched = self.coordinator.schedule
        off = self.coordinator.offset
        shift = timedelta(days=off)
        return [
            _event(d, w, sched.colors, off)
            for d, w in sched.pickups_between(start + shift, end + shift)
        ]
