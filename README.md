# ♻️ Centro Controllo Raccolta Differenziata

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
[![version](https://img.shields.io/badge/version-v2.2.1-blue.svg)](https://github.com/SalvatoreITA/Centro-Controllo-Differenziata/releases)
[![license](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![maintainer](https://img.shields.io/badge/maintainer-Salvatore_Lentini_--_DomHouse.it-green.svg)](https://www.domhouse.it)

## 📖 Descrizione

Custom component per Home Assistant che ti ricorda **quale bidone portare fuori**: inserisci il calendario dei ritiri del tuo comune e, all'orario che scegli, ricevi il promemoria **push** e l'annuncio su **Google** e **Alexa**.

Quando hai fatto, tocchi **✓ Portati fuori** direttamente sulla notifica. Si configura tutto dall'interfaccia.

**Indice:** [Caratteristiche](#caratteristiche) · [Requisiti](#requisiti) · [Installazione](#installazione) · [Configurazione](#configurazione) · [Eccezioni](#eccezioni) · [Entità](#entita) · [Notifiche](#notifiche) · [Azioni](#azioni) · [Card](#card) · [Dal package YAML](#package) · [Problemi comuni](#problemi)

<a id="caratteristiche"></a>

## ✨ Caratteristiche

- **Più rifiuti nello stesso giorno**, scelti dalla lista o scritti a mano.
- **Settimane alternate**: ogni rifiuto può passare tutte le settimane, solo nelle pari o solo nelle dispari.
- **Eccezioni** per festività e recuperi: salta, sposta o aggiungi un ritiro.
- **Sera prima o giorno stesso**: decidi tu quando ricevere il promemoria.
- **Conferma "Portati fuori"** dalla notifica push, dalla card o dallo switch.
- **Ripetizione** del promemoria finché nessuno conferma (di base è spenta).
- **Colore dei bidoni** a scelta, come quelli del tuo comune.
- **Calendario di Home Assistant** con tutti i ritiri.
- **Più calendari**: casa, casa al mare, ufficio...
- **Notifiche** push, Google e Alexa con un solo blueprint.
- Tutto in locale e le impostazioni sopravvivono ai riavvii.

<a id="requisiti"></a>

## 📋 Requisiti

- Home Assistant **2024.11** o successivo.
- Il calendario dei ritiri del tuo comune.
- *(Facoltativi, per le notifiche)*: l'app Home Assistant per il push, un motore TTS per Google, [Alexa Media Player](https://github.com/alandtse/alexa_media_player) per Alexa.

<a id="installazione"></a>

## 📦 Installazione

### Opzione A — HACS (consigliata)

1. In HACS apri il menu **⋮ → Repository personalizzati**.
2. Incolla `https://github.com/SalvatoreITA/Centro-Controllo-Differenziata`, tipo **Integrazione**, poi **Aggiungi**.
3. Cerca **Centro Controllo Raccolta Differenziata**, installalo e **riavvia** Home Assistant.

### Opzione B — Manuale

1. Copia la cartella `custom_components/centro_controllo_differenziata/` dentro `config/custom_components/`.
2. **Riavvia** Home Assistant.

<a id="configurazione"></a>

## ⚙️ Configurazione

Vai in **Impostazioni → Dispositivi e servizi → Aggiungi integrazione** e cerca **Centro Controllo Raccolta Differenziata**. I passaggi sono tre:

1. **Nome** del calendario, es. `Casa`: diventa parte degli entity_id.
2. **Calendario settimanale**: per ogni giorno scegli uno o più rifiuti.
3. **Colori dei bidoni**: un colore per ogni rifiuto che hai usato.

> ⚠️ Inserisci i rifiuti nel **giorno di ritiro**, cioè quando passa il camion. Se il nero passa di martedì, scrivilo di martedì: con la modalità *Sera prima* il promemoria arriva il lunedì sera.

Ogni giorno ha tre caselle:

| Casella | Quando vale |
| ----- | ----- |
| **Ogni settimana** | Sempre. |
| **Solo settimane pari** | Settimane con numero pari (numerazione ISO). |
| **Solo settimane dispari** | Settimane con numero dispari (numerazione ISO). |

In lista trovi Umido, Plastica, Carta, Vetro, Lattine, Indifferenziato, Verde e Pannolini. Per un altro rifiuto **scrivilo e premi Invio**.

Per cambiare qualcosa in un secondo momento usa **Configura**.

<a id="eccezioni"></a>

## 🎄 Eccezioni

Da **Configura → Aggiungi eccezione**:

| Tipo | Cosa fa |
| ----- | ----- |
| **Salta** | Quel giorno non si ritira. |
| **Sposta** | Il ritiro passa alla nuova data. |
| **Aggiungi** | Ritiro in più in quella data. |

Con *Salta* e *Sposta* puoi scegliere i singoli rifiuti: se lasci vuoto vale per tutto il giorno. Da **Rimuovi eccezioni** puoi cancellare in un colpo anche tutte quelle passate.

> ℹ️ Negli anni con 53 settimane, come il 2026, la settimana 53 e la 1 sono tutte e due dispari. Se nel tuo comune l'alternanza continua regolare, correggi quelle date con un'eccezione.

<a id="entita"></a>

## 📊 Entità create

Esempio con nome `Casa`:

| Entità | Cosa indica |
| ----- | ----- |
| `sensor.differenziata_casa_da_portare_fuori` | I rifiuti da portare fuori: stasera con *Sera prima*, oggi con *Giorno stesso*. |
| `sensor.differenziata_casa_prossimo_ritiro` | Il prossimo ritiro. Negli attributi trovi data, giorni mancanti e la settimana. |
| `sensor.differenziata_casa_rifiuto_oggi` | Cosa ritirano oggi. |
| `sensor.differenziata_casa_rifiuto_domani` | Cosa ritirano domani. |
| `binary_sensor.differenziata_casa_ritiro_oggi` | Acceso se oggi passa il camion. |
| `binary_sensor.differenziata_casa_da_esporre` | Acceso se c'è qualcosa da portare fuori e non l'hai ancora confermato. |
| `calendar.differenziata_casa_calendario` | Tutti i ritiri nel calendario di Home Assistant. |

**Comandi e impostazioni:**

| Entità | Cosa fa |
| ----- | ----- |
| `switch.differenziata_casa_portati_fuori` | Conferma e ferma le ripetizioni. A mezzanotte si azzera da solo. |
| `time.differenziata_casa_orario_notifica` | Orario del promemoria (di base 20:00). |
| `select.differenziata_casa_modalita_promemoria` | *Sera prima del ritiro* (di base) o *Giorno stesso del ritiro*. |
| `number.differenziata_casa_ripeti_ogni` | Minuti tra una ripetizione e l'altra. Con `0` (di base) non ripete. |
| `number.differenziata_casa_ripetizioni_max` | Numero massimo di ripetizioni (di base 3). |
| `switch.differenziata_casa_notifica_push` / `_notifica_google` / `_notifica_alexa` | Canali di notifica (di base è attivo solo il push). |

Con *Sera prima* la card e il calendario mostrano i bidoni nel giorno in cui vanno portati fuori. Con *Giorno stesso* li mostrano nel giorno del ritiro.

<a id="notifiche"></a>

## 🔔 Notifiche (blueprint)

[![Importa blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FSalvatoreITA%2FCentro-Controllo-Differenziata%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdomhouse%2Fnotifiche_differenziata.yaml)

Importa il blueprint e crea **un'automazione per ogni calendario**:

- **Calendario**: quello creato nell'integrazione.
- **Dispositivi notifica push**: scegli dalla tendina i telefoni con l'app Home Assistant.
- **Altri servizi notifica push** *(facoltativo)*: per Telegram, gruppi notify e simili.
- **Notifica di Home Assistant** *(facoltativo)*: lo stesso messaggio anche nell'interfaccia.
- **Google**: media player e motore TTS.
- **Alexa**: media player di Alexa Media Player.
- **Condizioni** *(facoltative)*: voce solo con allarme disinserito, nessun avviso quando sei in vacanza.

Il promemoria push è questo:

```
♻ Differenziata Casa
📌 Stasera porta fuori i bidoni
🗑 Rifiuti: Nero + Umido
📅 Ritiro: Martedì 17/11
```

Se attivi le ripetizioni, le successive arrivano con *📌 Ancora da portare fuori!*. Nei giorni senza ritiro ricevi *📌 Stasera non si butta niente* con il prossimo ritiro: se non ti serve, spegni **Avvisa anche quando non c'è ritiro**.

**Frasi vocali:** le puoi cambiare tutte. Segnaposto disponibili: `{{ frase }}` (*il sacco dell'umido e il sacco della plastica*), `{{ testo }}` (*Umido + Plastica*), `{{ quando }}` (*Stasera* / *Oggi*), `{{ giorno }}` e `{{ nome }}`.

Per le tue automazioni puoi ascoltare l'evento `centro_controllo_differenziata_promemoria`.

<a id="azioni"></a>

## 🛠️ Azioni

| Azione | Cosa fa |
| ----- | ----- |
| `centro_controllo_differenziata.invia_promemoria` | Invia subito il promemoria, utile per provare il blueprint. |
| `centro_controllo_differenziata.segna_portati_fuori` | Conferma che i bidoni sono fuori. Con `fatto: false` annulla. |

<a id="card"></a>

## 🎨 Card Lovelace dedicata

Per vedere tutto in plancia c'è la **[DomHouse Differenziata Card](https://github.com/SalvatoreITA/domhouse-differenziata-card)**: mostra i bidoni colorati della settimana e il pulsante per confermare. Si installa da HACS come repository personalizzato di tipo **Dashboard**.

[![Anteprima della DomHouse Differenziata Card](https://raw.githubusercontent.com/SalvatoreITA/domhouse-differenziata-card/main/images/preview.png)](https://github.com/SalvatoreITA/domhouse-differenziata-card)

<a id="package"></a>

## 🔁 Passaggio dal package YAML

Se usi il package **Centro Controllo Raccolta Differenziata** di DomHouse.it:

1. Annota i rifiuti di ogni giorno e l'orario.
2. Rimuovi il file da `packages/` e riavvia.
3. Installa l'integrazione e inserisci i rifiuti **nel giorno di ritiro**. Nel package li scrivevi nel giorno in cui li portavi fuori, quindi vanno spostati **un giorno avanti**.
4. Importa il blueprint e crea l'automazione.

Nelle tue card sostituisci `sensor.raccolta_differenziata` con `sensor.differenziata_casa_da_portare_fuori`.

<a id="problemi"></a>

## 🔧 Problemi comuni

- **Il promemoria arriva il giorno sbagliato**: controlla di aver inserito i rifiuti nel giorno di ritiro e che la *Modalità promemoria* sia quella giusta.
- **Non arriva nessuna notifica**: lo switch del canale deve essere acceso e l'automazione creata dal blueprint deve essere attiva. Se *Portati fuori* è già acceso, il promemoria non parte.
- **Google e Alexa non parlano**: di base i loro switch sono spenti. Se hai indicato un allarme, deve essere disinserito.
- **Il push non arriva**: se hai rinominato il telefono in Home Assistant, il nome del servizio può essere diverso. Scrivilo a mano in *Altri servizi notifica push*.
- **Settimane pari e dispari invertite**: guarda l'attributo `numero_settimana` del sensore *Prossimo ritiro* e confrontalo con il calendario del comune.

## ☕ Supporta il Progetto

Ogni piccolo supporto fa un'enorme differenza: mi aiuta a mantenere vivo l'entusiasmo e mi stimola a creare e condividere nuove soluzioni per la community. Grazie di cuore per il tuo aiuto! 🚀

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/salvatore_dh)

## 📄 Licenza

Distribuito con licenza [MIT](LICENSE).

## ❤️ Crediti
Sviluppato da [Salvatore Lentini - DomHouse.it](https://www.domhouse.it)
