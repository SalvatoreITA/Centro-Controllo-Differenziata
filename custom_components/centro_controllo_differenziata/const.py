"""Costanti per l'integrazione Centro Controllo Raccolta Differenziata (DomHouse.it)."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "centro_controllo_differenziata"
VERSION = "2.2.1"
MANUFACTURER = "DomHouse.it"
MODEL = "Centro Controllo Raccolta Differenziata"

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.CALENDAR,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TIME,
]

# Prefisso entity_id: es. sensor.differenziata_casa_prossimo_ritiro
ENTITY_PREFIX = "differenziata"

# ---- Config entry ----
CONF_NAME = "nome"
DEFAULT_NAME = "Casa"

# ---- Options: calendario e eccezioni ----
OPT_WEEK = "settimana"          # {giorno: {"ogni": [...], "pari": [...], "dispari": [...]}}
OPT_EXCEPTIONS = "eccezioni"    # [{id, data, tipo, nuova_data, rifiuti}]
OPT_COLORS = "colori"           # {id_rifiuto: "#RRGGBB"} colore del bidone
FREQ_EVERY = "ogni"
FREQ_EVEN = "pari"
FREQ_ODD = "dispari"
FREQS = [FREQ_EVERY, FREQ_EVEN, FREQ_ODD]

EXC_SKIP = "salta"
EXC_MOVE = "sposta"
EXC_ADD = "aggiungi"
EXC_TYPES = [EXC_SKIP, EXC_MOVE, EXC_ADD]

# ---- Storage ----
STORAGE_VERSION = 1

# ---- Giorni (indice = datetime.weekday()) ----
DAYS: list[tuple[str, str]] = [
    ("lunedi", "Lunedì"),
    ("martedi", "Martedì"),
    ("mercoledi", "Mercoledì"),
    ("giovedi", "Giovedì"),
    ("venerdi", "Venerdì"),
    ("sabato", "Sabato"),
    ("domenica", "Domenica"),
]
DAY_SLUGS = [slug for slug, _ in DAYS]

# ---- Rifiuti standard: id -> (etichetta, frase con articolo, icona, colore) ----
WASTES: dict[str, dict[str, str]] = {
    "umido": {"label": "Umido", "frase": "il sacco dell'umido", "icon": "mdi:food-apple-outline", "color": "#8D6E63"},
    "plastica": {"label": "Plastica", "frase": "il sacco della plastica", "icon": "mdi:bottle-soda-classic-outline", "color": "#F4C430"},
    "carta": {"label": "Carta", "frase": "il sacco della carta", "icon": "mdi:newspaper-variant-outline", "color": "#2E86DE"},
    "vetro": {"label": "Vetro", "frase": "il sacco del vetro", "icon": "mdi:glass-fragile", "color": "#27AE60"},
    "lattine": {"label": "Lattine", "frase": "il sacco delle lattine", "icon": "mdi:recycle-variant", "color": "#7FB3D5"},
    "indifferenziato": {"label": "Indifferenziato", "frase": "il sacco dell'indifferenziato", "icon": "mdi:trash-can-outline", "color": "#7F8C8D"},
    "verde": {"label": "Verde", "frase": "il sacco del verde", "icon": "mdi:leaf", "color": "#6AB04C"},
    "pannolini": {"label": "Pannolini", "frase": "il sacco dei pannolini", "icon": "mdi:human-baby-changing-table", "color": "#E84393"},
}
CUSTOM_ICON = "mdi:delete-variant"
CUSTOM_COLOR = "#9B59B6"

NO_PICKUP_LABEL = "Nessun ritiro"

# ---- Impostazioni regolabili a runtime (entità, persistenti su Store) ----
KEY_TIME = "orario_notifica"
KEY_MODE = "modalita_promemoria"
KEY_REPEAT_EVERY = "ripeti_ogni"
KEY_REPEAT_MAX = "ripetizioni_max"
KEY_NOTIFY_PUSH = "notifica_push"
KEY_NOTIFY_ALEXA = "notifica_alexa"
KEY_NOTIFY_GOOGLE = "notifica_google"
NOTIFY_KEYS = [KEY_NOTIFY_PUSH, KEY_NOTIFY_ALEXA, KEY_NOTIFY_GOOGLE]

MODE_EVENING = "sera_prima"
MODE_MORNING = "mattina_stessa"
MODES = [MODE_EVENING, MODE_MORNING]

DEFAULT_SETTINGS: dict = {
    KEY_TIME: "20:00:00",
    KEY_MODE: MODE_EVENING,
    KEY_REPEAT_EVERY: 0,      # minuti, 0 = nessuna ripetizione
    KEY_REPEAT_MAX: 3,
    KEY_NOTIFY_PUSH: True,
    KEY_NOTIFY_ALEXA: False,
    KEY_NOTIFY_GOOGLE: False,
}

REPEAT_EVERY_MIN, REPEAT_EVERY_MAX = 0, 240
REPEAT_MAX_MIN, REPEAT_MAX_MAX = 1, 10

# ---- Chiavi entità ----
KEY_TODAY = "rifiuto_oggi"
KEY_TOMORROW = "rifiuto_domani"
KEY_NEXT = "prossimo_ritiro"
KEY_TAKE_OUT = "da_portare_fuori"
KEY_PICKUP_TODAY = "ritiro_oggi"
KEY_TO_EXPOSE = "da_esporre"
KEY_DONE = "portati_fuori"
KEY_CALENDAR = "calendario"

# ---- Evento promemoria (lo ascolta il blueprint) ----
EVENT_REMINDER = f"{DOMAIN}_promemoria"
# Prefisso azione notifica push "Fatto": DIFFERENZIATA_FATTO_<entry_id>
ACTION_DONE_PREFIX = "DIFFERENZIATA_FATTO_"

# ---- Servizi ----
SERVICE_SEND_REMINDER = "invia_promemoria"
SERVICE_MARK_DONE = "segna_portati_fuori"

LOOKAHEAD_DAYS = 60
