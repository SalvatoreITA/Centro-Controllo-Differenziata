"""Calcolo dei ritiri: regole settimanali (ogni / pari / dispari) + eccezioni.

Logica pura, senza dipendenze da Home Assistant: usata da coordinator,
sensori e calendario. Tutte le date sono giorni di RITIRO.

Settimane pari/dispari = numero di settimana ISO (quello stampato sui
calendari comunali). A cavallo d'anno con la settimana 53 usa le eccezioni.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from .const import (
    CUSTOM_COLOR,
    CUSTOM_ICON,
    DAY_SLUGS,
    DAYS,
    EXC_ADD,
    EXC_MOVE,
    EXC_SKIP,
    FREQ_EVEN,
    FREQ_EVERY,
    FREQ_ODD,
    NO_PICKUP_LABEL,
    WASTES,
)


def _dedupe(items: list[str]) -> list[str]:
    out: list[str] = []
    for item in items:
        if item and item not in out:
            out.append(item)
    return out


def waste_id(waste: str) -> str:
    """Id stabile: chiave standard (es. umido) oppure il testo scritto a mano."""
    w = waste.strip()
    return w.lower() if w.lower() in WASTES else w


def waste_info(waste: str, colors: dict[str, str] | None = None) -> dict[str, str]:
    """Etichetta/frase/icona/colore bidone di un rifiuto (standard o personalizzato)."""
    wid = waste_id(waste)
    std = WASTES.get(wid)
    if std:
        info = {"id": wid, **std}
    else:
        info = {"id": wid, "label": wid, "frase": f"il sacco {wid.lower()}", "icon": CUSTOM_ICON, "color": CUSTOM_COLOR}
    if colors and colors.get(wid):
        info["color"] = colors[wid]
    return info


def join_it(parts: list[str]) -> str:
    """'a', 'a e b', 'a, b e c'."""
    if not parts:
        return ""
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + " e " + parts[-1]


class WasteSchedule:
    """Calendario settimanale + eccezioni."""

    def __init__(
        self,
        week: dict[str, dict[str, list[str]]] | None,
        exceptions: list[dict] | None,
        colors: dict[str, str] | None = None,
    ) -> None:
        self.week = week or {}
        self.exceptions = exceptions or []
        self.colors = colors or {}

    def used_wastes(self) -> list[str]:
        """Tutti i rifiuti usati nel calendario e nelle eccezioni (id, in ordine)."""
        items: list[str] = []
        for rules in self.week.values():
            for lst in (rules or {}).values():
                items += [waste_id(w) for w in lst or []]
        for exc in self.exceptions:
            items += [waste_id(w) for w in exc.get("rifiuti") or []]
        return _dedupe(items)

    def describe_exposure(self, day: date, offset: int) -> dict[str, Any]:
        """Vista per giorno di ESPOSIZIONE: offset 1 = sera prima (mostra il ritiro di domani)."""
        pickup = day + timedelta(days=offset)
        desc = self.describe(pickup)
        desc.update(
            {
                "data": day.isoformat(),
                "giorno": DAYS[day.weekday()][1],
                "data_ritiro": pickup.isoformat(),
                "giorno_ritiro": DAYS[pickup.weekday()][1],
            }
        )
        return desc

    def next_exposure(self, start: date, offset: int, days: int) -> dict[str, Any] | None:
        for i in range(days + 1):
            desc = self.describe_exposure(start + timedelta(days=i), offset)
            if desc["ritiro"]:
                desc["giorni_mancanti"] = i
                return desc
        return None

    def describe(self, day: date | None, wastes: list[str] | None = None) -> dict[str, Any]:
        if wastes is None:
            wastes = self.wastes_on(day) if day else []
        return describe(day, wastes, self.colors)

    # ------------------------------------------------------------ base rules
    def base(self, day: date) -> list[str]:
        rules = self.week.get(DAY_SLUGS[day.weekday()], {}) or {}
        items = list(rules.get(FREQ_EVERY, []) or [])
        if day.isocalendar()[1] % 2 == 0:
            items += rules.get(FREQ_EVEN, []) or []
        else:
            items += rules.get(FREQ_ODD, []) or []
        return _dedupe(items)

    # ------------------------------------------------------------ with exceptions
    def wastes_on(self, day: date) -> list[str]:
        iso = day.isoformat()
        result = self.base(day)

        for exc in self.exceptions:
            tipo = exc.get("tipo")
            chosen = list(exc.get("rifiuti") or [])
            if exc.get("data") == iso and tipo in (EXC_SKIP, EXC_MOVE):
                remove = chosen or self.base(day)
                result = [w for w in result if w not in remove]

        for exc in self.exceptions:
            tipo = exc.get("tipo")
            chosen = list(exc.get("rifiuti") or [])
            if tipo == EXC_ADD and exc.get("data") == iso:
                result += chosen
            elif tipo == EXC_MOVE and exc.get("nuova_data") == iso:
                try:
                    origin = date.fromisoformat(exc["data"])
                except (KeyError, ValueError):
                    continue
                result += chosen or self.base(origin)

        return _dedupe(result)

    def next_pickup(self, start: date, days: int) -> tuple[date, list[str]] | None:
        for offset in range(days + 1):
            day = start + timedelta(days=offset)
            wastes = self.wastes_on(day)
            if wastes:
                return day, wastes
        return None

    def pickups_between(self, start: date, end: date) -> list[tuple[date, list[str]]]:
        """Ritiri da start (incluso) a end (escluso)."""
        out = []
        day = start
        while day < end:
            wastes = self.wastes_on(day)
            if wastes:
                out.append((day, wastes))
            day += timedelta(days=1)
        return out


def describe(day: date | None, wastes: list[str], colors: dict[str, str] | None = None) -> dict[str, Any]:
    """Pacchetto pronto per sensori/evento/card."""
    infos = [waste_info(w, colors) for w in wastes]
    return {
        "data": day.isoformat() if day else None,
        "giorno": DAYS[day.weekday()][1] if day else None,
        "rifiuti": [i["label"] for i in infos],
        "testo": " + ".join(i["label"] for i in infos) if infos else NO_PICKUP_LABEL,
        "frase": join_it([i["frase"] for i in infos]),
        "dettagli": infos,
        "ritiro": bool(infos),
    }
