"""Coordinator del Centro Controllo Raccolta Differenziata.

Sulla falsariga di Batterie/Elettrodomestici/Light Pir: un coordinator per ogni
calendario tiene la logica e PERSISTE su Store le impostazioni regolabili a
runtime (orario, modalità, ripetizioni, canali) e la conferma "portati fuori".

Il calendario (rifiuti per giorno, settimane pari/dispari, eccezioni) sta nelle
opzioni della config entry, modificabili da "Configura".

All'orario impostato lancia l'evento `centro_controllo_differenziata_promemoria`
con tutto pronto (testo, frase grammaticale, canali...): il blueprint invia
voce/push. Se attivo, ripete il promemoria finché qualcuno non conferma
(switch "Portati fuori" o pulsante "Fatto" nella notifica push).
"""

from __future__ import annotations

from datetime import date, datetime, time as dt_time, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later, async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify

from .const import (
    ACTION_DONE_PREFIX,
    CONF_NAME,
    DEFAULT_NAME,
    DEFAULT_SETTINGS,
    DOMAIN,
    EVENT_REMINDER,
    KEY_MODE,
    KEY_NOTIFY_ALEXA,
    KEY_NOTIFY_GOOGLE,
    KEY_NOTIFY_PUSH,
    KEY_REPEAT_EVERY,
    KEY_REPEAT_MAX,
    KEY_TIME,
    LOOKAHEAD_DAYS,
    MODE_EVENING,
    OPT_COLORS,
    OPT_EXCEPTIONS,
    OPT_WEEK,
    STORAGE_VERSION,
)
from .schedule import WasteSchedule

_LOGGER = logging.getLogger(__name__)


class DifferenziataCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Stato + logica di un calendario della raccolta differenziata."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=f"{DOMAIN}_{entry.entry_id}"
        )
        self.entry = entry
        self.entry_id = entry.entry_id
        self.calendar_name: str = entry.data.get(CONF_NAME, DEFAULT_NAME)
        self.slug: str = slugify(self.calendar_name) or "casa"
        self.action_done = f"{ACTION_DONE_PREFIX}{entry.entry_id}"
        self._store: Store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        self.settings: dict[str, Any] = dict(DEFAULT_SETTINGS)
        self.schedule = WasteSchedule(None, None)
        self.done_for: str | None = None          # data ritiro confermata
        self.last_reminder: datetime | None = None
        self._repeat_count = 0
        self._unsubs: list[CALLBACK_TYPE] = []
        self._unsub_reminder: CALLBACK_TYPE | None = None
        self._unsub_repeat: CALLBACK_TYPE | None = None

    # ------------------------------------------------------------------ setup
    async def async_setup(self) -> None:
        stored = await self._store.async_load() or {}
        for key, default in DEFAULT_SETTINGS.items():
            self.settings[key] = stored.get(key, default)
        self.done_for = stored.get("done_for")
        if stored.get("last_reminder"):
            self.last_reminder = dt_util.parse_datetime(stored["last_reminder"])

        self.load_options()
        self._unsubs.append(
            async_track_time_change(self.hass, self._handle_midnight, hour=0, minute=0, second=1)
        )
        self._unsubs.append(
            self.hass.bus.async_listen("mobile_app_notification_action", self._handle_push_action)
        )
        self._schedule_reminder()
        self.async_set_updated_data(self._build_data())

    def load_options(self) -> None:
        opts = self.entry.options
        self.schedule = WasteSchedule(
            opts.get(OPT_WEEK), opts.get(OPT_EXCEPTIONS), opts.get(OPT_COLORS)
        )

    @callback
    def async_options_updated(self) -> None:
        self.load_options()
        self.async_set_updated_data(self._build_data())

    @callback
    def async_shutdown_listeners(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        self._cancel_repeat()
        if self._unsub_reminder:
            self._unsub_reminder()
            self._unsub_reminder = None

    # --------------------------------------------------------------- schedule
    def _reminder_time(self) -> dt_time:
        return dt_util.parse_time(str(self.settings.get(KEY_TIME))) or dt_time(20, 0)

    @callback
    def _schedule_reminder(self) -> None:
        if self._unsub_reminder:
            self._unsub_reminder()
        t = self._reminder_time()
        self._unsub_reminder = async_track_time_change(
            self.hass, self._handle_reminder, hour=t.hour, minute=t.minute, second=t.second
        )

    @callback
    def _handle_midnight(self, _now: datetime) -> None:
        self._cancel_repeat()
        self.async_set_updated_data(self._build_data())

    @callback
    def _handle_reminder(self, _now: datetime) -> None:
        self.hass.async_create_task(self.async_fire_reminder(manual=False))

    @callback
    def _handle_push_action(self, event: Event) -> None:
        if event.data.get("action") == self.action_done:
            self.hass.async_create_task(self.async_set_done(True))

    # ------------------------------------------------------------------- data
    @property
    def evening_mode(self) -> bool:
        return self.settings.get(KEY_MODE) == MODE_EVENING

    def target_date(self) -> date:
        """Giorno di ritiro a cui si riferisce il promemoria di oggi."""
        today = dt_util.now().date()
        return today + timedelta(days=1) if self.evening_mode else today

    @property
    def offset(self) -> int:
        """1 = sera prima: i rifiuti si mostrano il giorno prima del ritiro."""
        return 1 if self.evening_mode else 0

    @property
    def is_done(self) -> bool:
        return self.done_for == self.target_date().isoformat()

    def _build_data(self) -> dict[str, Any]:
        today = dt_util.now().date()
        sched = self.schedule
        target = self.target_date()

        # "Sera prima": il ritiro di oggi è già fuori da ieri sera, si conta da domani
        nxt = sched.next_pickup(today + timedelta(days=self.offset), LOOKAHEAD_DAYS)
        next_desc = sched.describe(*nxt) if nxt else sched.describe(None, [])
        next_desc["giorni_mancanti"] = (nxt[0] - today).days if nxt else None

        target_desc = sched.describe(target)
        week_no = today.isocalendar()[1]

        return {
            "oggi": sched.describe(today),
            "domani": sched.describe(today + timedelta(days=1)),
            "prossimo": next_desc,
            "promemoria": target_desc,
            # vista per giorno di esposizione (sfalsata di 1 con "sera prima")
            "settimana": [
                sched.describe_exposure(today + timedelta(days=i), self.offset)
                for i in range(7)
            ],
            "esposizione": sched.next_exposure(today, self.offset, LOOKAHEAD_DAYS)
            or sched.describe_exposure(today, self.offset),
            "numero_settimana": week_no,
            "settimana_pari": week_no % 2 == 0,
            "portati_fuori": self.is_done,
            "da_esporre": target_desc["ritiro"] and not self.is_done,
        }

    async def _async_update_data(self) -> dict[str, Any]:
        return self._build_data()

    # ---------------------------------------------------------------- setters
    async def async_set_setting(self, key: str, value: Any) -> None:
        self.settings[key] = value
        await self._async_save()
        if key == KEY_TIME:
            self._schedule_reminder()
        if key in (KEY_REPEAT_EVERY, KEY_MODE):
            self._cancel_repeat()
        self.async_set_updated_data(self._build_data())

    async def async_set_done(self, done: bool) -> None:
        self.done_for = self.target_date().isoformat() if done else None
        if done:
            self._cancel_repeat()
        await self._async_save()
        self.async_set_updated_data(self._build_data())

    async def _async_save(self) -> None:
        await self._store.async_save(
            {
                **self.settings,
                "done_for": self.done_for,
                "last_reminder": self.last_reminder.isoformat() if self.last_reminder else None,
            }
        )

    # --------------------------------------------------------------- reminder
    @callback
    def _cancel_repeat(self) -> None:
        if self._unsub_repeat:
            self._unsub_repeat()
            self._unsub_repeat = None
        self._repeat_count = 0

    @callback
    def _schedule_repeat(self) -> None:
        every = int(self.settings.get(KEY_REPEAT_EVERY) or 0)
        if every <= 0 or self._repeat_count >= int(self.settings.get(KEY_REPEAT_MAX) or 0):
            return

        @callback
        def _fire(_now: datetime) -> None:
            self._unsub_repeat = None
            if self.is_done:
                return
            self._repeat_count += 1
            self.hass.async_create_task(self._async_fire(manual=False, repeat=self._repeat_count))

        self._unsub_repeat = async_call_later(self.hass, timedelta(minutes=every), _fire)

    async def async_fire_reminder(self, manual: bool = True) -> None:
        self._cancel_repeat()
        await self._async_fire(manual=manual, repeat=0)

    async def _async_fire(self, manual: bool, repeat: int) -> None:
        data = self._build_data()
        target = data["promemoria"]
        self.last_reminder = dt_util.now()
        await self._async_save()

        quando = "Stasera" if self.evening_mode else "Oggi"
        # prossimo ritiro a partire dal giorno del promemoria (non da oggi)
        found = self.schedule.next_pickup(self.target_date(), LOOKAHEAD_DAYS)
        nxt = self.schedule.describe(*found) if found else self.schedule.describe(None, [])
        nxt["giorni_mancanti"] = (found[0] - dt_util.now().date()).days if found else None

        def _short(iso: str | None) -> str | None:
            return date.fromisoformat(iso).strftime("%d/%m") if iso else None
        self.hass.bus.async_fire(
            EVENT_REMINDER,
            {
                "entry_id": self.entry_id,
                "nome": self.calendar_name,
                "slug": self.slug,
                "data_ritiro": target["data"],
                "data_breve": _short(target["data"]),
                "giorno": target["giorno"],
                "prossimo_testo": nxt["testo"],
                "prossimo_giorno": nxt.get("giorno"),
                "prossimo_data_breve": _short(nxt.get("data")),
                "prossimo_giorni_mancanti": nxt.get("giorni_mancanti"),
                "rifiuti": target["rifiuti"],
                "testo": target["testo"],
                "frase": target["frase"],
                "rifiuto": target["testo"],   # compatibilità v2.0
                "ritiro": target["ritiro"],
                "quando": quando,
                "ripetizione": repeat,
                "portati_fuori": self.is_done,
                "azione_fatto": self.action_done,
                "notifica_push": bool(self.settings[KEY_NOTIFY_PUSH]),
                "notifica_alexa": bool(self.settings[KEY_NOTIFY_ALEXA]),
                "notifica_google": bool(self.settings[KEY_NOTIFY_GOOGLE]),
                "manuale": manual,
            },
        )
        _LOGGER.debug("Promemoria '%s' (rip. %s): %s", self.calendar_name, repeat, target["testo"])

        if target["ritiro"] and not self.is_done:
            self._schedule_repeat()
        self.async_set_updated_data(data)
