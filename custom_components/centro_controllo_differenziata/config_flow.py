"""Config flow + options flow.

- Creazione: nome del calendario, poi la settimana (ogni giorno può avere
  più rifiuti, anche a settimane alternate).
- "Configura": menu con Calendario settimanale / Aggiungi eccezione /
  Rimuovi eccezioni. Orario, modalità, ripetizioni e canali restano entità
  (come in Batterie e Light Pir).
"""

from __future__ import annotations

from datetime import date
from typing import Any
import uuid

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult, section
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.selector import (
    ColorRGBSelector,
    DateSelector,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)
from homeassistant.util import slugify

from .const import (
    CONF_NAME,
    DAY_SLUGS,
    DAYS,
    DEFAULT_NAME,
    DOMAIN,
    EXC_ADD,
    EXC_MOVE,
    EXC_SKIP,
    EXC_TYPES,
    FREQS,
    OPT_COLORS,
    OPT_EXCEPTIONS,
    OPT_WEEK,
    WASTES,
)
from .schedule import WasteSchedule, waste_info


# ---------------------------------------------------------------- colori bidoni
def _hex_to_rgb(color: str) -> list[int]:
    c = color.lstrip("#")
    return [int(c[i : i + 2], 16) for i in (0, 2, 4)]


def _rgb_to_hex(rgb: list[int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(*[max(0, min(255, int(v))) for v in rgb])


def _colors_schema(sched: WasteSchedule) -> tuple[vol.Schema, dict[str, str]]:
    """Un selettore colore per ogni rifiuto usato. Chiave campo = nome del rifiuto."""
    fields: dict = {}
    label_to_id: dict[str, str] = {}
    for wid in sched.used_wastes():
        info = waste_info(wid, sched.colors)
        label_to_id[info["label"]] = wid
        fields[vol.Required(info["label"], default=_hex_to_rgb(info["color"]))] = ColorRGBSelector()
    return vol.Schema(fields), label_to_id


def _colors_from_input(user_input: dict[str, Any], label_to_id: dict[str, str], old: dict[str, str]) -> dict[str, str]:
    colors = dict(old or {})
    for label, rgb in user_input.items():
        if label in label_to_id and rgb:
            colors[label_to_id[label]] = _rgb_to_hex(rgb)
    return colors


def _waste_selector() -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=[SelectOptionDict(value=k, label=v["label"]) for k, v in WASTES.items()],
            multiple=True,
            custom_value=True,   # rifiuti personalizzati: scrivi e premi invio
            mode=SelectSelectorMode.DROPDOWN,
        )
    )


def _week_schema(week: dict[str, Any]) -> vol.Schema:
    """Una sezione per giorno, con 3 box multi-rifiuto: ogni / pari / dispari."""
    fields: dict = {}
    for slug in DAY_SLUGS:
        rules = week.get(slug, {}) or {}
        has_any = any(rules.get(f) for f in FREQS)
        fields[vol.Required(slug)] = section(
            vol.Schema(
                {
                    vol.Optional(freq, default=list(rules.get(freq, []) or [])): _waste_selector()
                    for freq in FREQS
                }
            ),
            {"collapsed": not has_any and slug not in ("lunedi",)},
        )
    return vol.Schema(fields)


def _clean_week(user_input: dict[str, Any]) -> dict[str, Any]:
    week: dict[str, Any] = {}
    for slug in DAY_SLUGS:
        rules = user_input.get(slug, {}) or {}
        week[slug] = {f: [w.strip() for w in rules.get(f, []) if w and w.strip()] for f in FREQS}
    return week


def _fmt_date(iso: str | None) -> str:
    if not iso:
        return ""
    d = date.fromisoformat(iso)
    return f"{DAYS[d.weekday()][1][:3]} {d.strftime('%d/%m/%Y')}"


def exception_label(exc: dict[str, Any]) -> str:
    wastes = ", ".join(waste_info(w)["label"] for w in exc.get("rifiuti") or []) or "tutto"
    tipo = exc.get("tipo")
    if tipo == EXC_MOVE:
        text = f"{_fmt_date(exc['data'])} → {_fmt_date(exc.get('nuova_data'))} · sposta {wastes}"
    elif tipo == EXC_ADD:
        text = f"{_fmt_date(exc['data'])} · aggiungi {wastes}"
    else:
        text = f"{_fmt_date(exc['data'])} · salta {wastes}"
    if exc.get("nota"):
        text += f" ({exc['nota']})"
    return text


class DifferenziataConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._name: str = DEFAULT_NAME
        self._week: dict[str, Any] = {}
        self._label_to_id: dict[str, str] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        return DifferenziataOptionsFlow(config_entry)

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            if not slugify(name):
                errors[CONF_NAME] = "nome_non_valido"
            else:
                await self.async_set_unique_id(slugify(name))
                self._abort_if_unique_id_configured()
                self._name = name
                return await self.async_step_settimana()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_NAME, default=DEFAULT_NAME): str}),
            errors=errors,
        )

    async def async_step_settimana(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        if user_input is not None:
            self._week = _clean_week(user_input)
            if not WasteSchedule(self._week, []).used_wastes():
                return self._create({})
            return await self.async_step_colori()
        return self.async_show_form(step_id="settimana", data_schema=_week_schema({}))

    async def async_step_colori(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        sched = WasteSchedule(self._week, [])
        if user_input is not None:
            return self._create(_colors_from_input(user_input, self._label_to_id, {}))
        schema, self._label_to_id = _colors_schema(sched)
        return self.async_show_form(step_id="colori", data_schema=schema)

    def _create(self, colors: dict[str, str]) -> FlowResult:
        return self.async_create_entry(
            title=f"Differenziata {self._name}",
            data={CONF_NAME: self._name},
            options={OPT_WEEK: self._week, OPT_EXCEPTIONS: [], OPT_COLORS: colors},
        )


class DifferenziataOptionsFlow(config_entries.OptionsFlow):
    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._entry = config_entry
        self._pending: dict[str, Any] = {}
        self._label_to_id: dict[str, str] = {}

    @property
    def _opts(self) -> dict[str, Any]:
        return {OPT_WEEK: {}, OPT_EXCEPTIONS: [], OPT_COLORS: {}, **self._entry.options, **self._pending}

    def _save(self, **changes: Any) -> FlowResult:
        return self.async_create_entry(title="", data={**self._opts, **changes})

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        return self.async_show_menu(
            step_id="init",
            menu_options=["settimana", "colori", "eccezione_aggiungi", "eccezione_rimuovi"],
        )

    # ------------------------------------------------------------ settimana
    async def async_step_settimana(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        if user_input is not None:
            # dopo il calendario si passa ai colori dei bidoni
            self._pending[OPT_WEEK] = _clean_week(user_input)
            return await self.async_step_colori()
        return self.async_show_form(
            step_id="settimana", data_schema=_week_schema(self._opts[OPT_WEEK])
        )

    # ------------------------------------------------------------ colori
    async def async_step_colori(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        opts = self._opts
        sched = WasteSchedule(opts[OPT_WEEK], opts[OPT_EXCEPTIONS], opts[OPT_COLORS])
        if user_input is not None:
            return self._save(
                **{OPT_COLORS: _colors_from_input(user_input, self._label_to_id, opts[OPT_COLORS])}
            )
        if not sched.used_wastes():
            if self._pending:
                return self._save()
            return self.async_abort(reason="nessun_rifiuto")
        schema, self._label_to_id = _colors_schema(sched)
        return self.async_show_form(step_id="colori", data_schema=schema)

    # ------------------------------------------------------------ eccezioni
    async def async_step_eccezione_aggiungi(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            tipo = user_input["tipo"]
            rifiuti = [w.strip() for w in user_input.get("rifiuti", []) if w and w.strip()]
            nuova = user_input.get("nuova_data")
            if tipo == EXC_MOVE and not nuova:
                errors["nuova_data"] = "nuova_data_obbligatoria"
            elif tipo == EXC_MOVE and nuova == user_input["data"]:
                errors["nuova_data"] = "stessa_data"
            elif tipo == EXC_ADD and not rifiuti:
                errors["rifiuti"] = "rifiuti_obbligatori"
            else:
                exc = {
                    "id": uuid.uuid4().hex[:8],
                    "data": user_input["data"],
                    "tipo": tipo,
                    "nuova_data": nuova if tipo == EXC_MOVE else None,
                    "rifiuti": rifiuti,
                    "nota": (user_input.get("nota") or "").strip(),
                }
                exceptions = sorted(
                    [*self._opts[OPT_EXCEPTIONS], exc], key=lambda e: e["data"]
                )
                return self._save(**{OPT_EXCEPTIONS: exceptions})

        schema = vol.Schema(
            {
                vol.Required("data"): DateSelector(),
                vol.Required("tipo", default=EXC_SKIP): SelectSelector(
                    SelectSelectorConfig(
                        options=EXC_TYPES,
                        translation_key="tipo_eccezione",
                        mode=SelectSelectorMode.LIST,
                    )
                ),
                vol.Optional("nuova_data"): DateSelector(),
                vol.Optional("rifiuti", default=[]): _waste_selector(),
                vol.Optional("nota", default=""): TextSelector(),
            }
        )
        return self.async_show_form(
            step_id="eccezione_aggiungi",
            data_schema=self.add_suggested_values_to_schema(schema, user_input or {}),
            errors=errors,
        )

    async def async_step_eccezione_rimuovi(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        exceptions = self._opts[OPT_EXCEPTIONS]
        if not exceptions:
            return self.async_abort(reason="nessuna_eccezione")

        if user_input is not None:
            remove = set(user_input.get("da_rimuovere", []))
            if user_input.get("rimuovi_passate"):
                today = date.today().isoformat()
                remove |= {
                    e["id"]
                    for e in exceptions
                    if max(e["data"], e.get("nuova_data") or e["data"]) < today
                }
            return self._save(**{OPT_EXCEPTIONS: [e for e in exceptions if e["id"] not in remove]})

        return self.async_show_form(
            step_id="eccezione_rimuovi",
            data_schema=vol.Schema(
                {
                    vol.Optional("da_rimuovere", default=[]): cv.multi_select(
                        {e["id"]: exception_label(e) for e in exceptions}
                    ),
                    vol.Optional("rimuovi_passate", default=False): bool,
                }
            ),
        )
