# ⚡ Centro Controllo Consumi

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
[![version](https://img.shields.io/badge/version-v1.0.0-blue.svg)](https://github.com/SalvatoreITA/Centro-Controllo-Consumi/releases)
[![license](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![maintainer](https://img.shields.io/badge/maintainer-Salvatore_Lentini_--_DomHouse.it-green.svg)](https://www.domhouse.it)

## 📖 Descrizione

Custom component per Home Assistant che ti dice **chi sta consumando in casa**: parte dai sensori di potenza che hai già, calcola i **kWh di oggi** di ogni elettrodomestico e trova gli **Altri Consumi**, cioè tutto quello che non hai sotto controllo.

Ogni sera, se vuoi, ti manda una notifica **push** con la classifica dal più energivoro al meno. Si configura tutto dall'interfaccia.

**Indice:** [Caratteristiche](#caratteristiche) · [Requisiti](#requisiti) · [Installazione](#installazione) · [Configurazione](#configurazione) · [Entità](#entita) · [Come funziona](#funziona) · [Report serale](#notifiche) · [Card](#card) · [Dal package YAML](#package) · [Problemi comuni](#problemi)

<a id="caratteristiche"></a>

## ✨ Caratteristiche

- **Bastano i sensori in W**: i kWh li calcola il component, non servono helper né contatori.
- **Altri Consumi** in W e in kWh: il totale della casa meno le voci che hai aggiunto.
- **Tutte le voci che vuoi**, anche aggiunte in un colpo solo.
- **Classifica del giorno** con kWh, percentuale e potenza attuale di ogni voce.
- **Azzeramento a mezzanotte** automatico, pronto per la Dashboard Energia.
- **Sopravvive ai riavvii**: i kWh di oggi ripartono da dove erano.
- **Report serale** con un blueprint, all'orario che scegli.

<a id="requisiti"></a>

## 📋 Requisiti

- Home Assistant **2025.1** o successivo.
- Un sensore con la **potenza totale della casa** in W o kW (Shelly EM, PZEM, contatore smart...).
- Uno o più sensori di **potenza** delle singole voci: prese smart, relè con misura, canali del quadro.

<a id="installazione"></a>

## 📦 Installazione

### Opzione A — HACS (consigliata)

1. In HACS apri il menu **⋮ → Repository personalizzati**.
2. Incolla `https://github.com/SalvatoreITA/Centro-Controllo-Consumi`, tipo **Integrazione**, poi **Aggiungi**.
3. Cerca **Centro Controllo Consumi**, installalo e **riavvia** Home Assistant.

### Opzione B — Manuale

1. Copia la cartella `custom_components/centro_controllo_consumi/` dentro `config/custom_components/`.
2. **Riavvia** Home Assistant.

<a id="configurazione"></a>

## ⚙️ Configurazione

Vai in **Impostazioni → Dispositivi e servizi → Aggiungi integrazione** e cerca **Centro Controllo Consumi**.

| Campo | Descrizione |
| ----- | ----- |
| **Sensore potenza casa (W)** | Il consumo totale della casa. |
| **Soglia minima lista dettaglio** | Sotto questi kWh la voce non compare nella lista (di base 0,1). |

Poi apri **Configura** e aggiungi le voci:

| Menu | Cosa fa |
| ----- | ----- |
| **Aggiungi una voce** | Un sensore, con nome e icona a scelta. |
| **Aggiungi più voci insieme** | Selezioni tutti i sensori in una volta: i nomi vengono presi da lì. |
| **Modifica una voce** | Cambia sensore, nome o icona. |
| **Rimuovi voci** | Toglie una o più voci e i loro sensori. |
| **Impostazioni generali** | Cambia il sensore della casa e la soglia. |

> ℹ️ Usa sensori di **potenza** (W o kW), non di energia (kWh).

<a id="entita"></a>

## 📊 Entità create

| Entità | Cosa indica |
| ----- | ----- |
| `sensor.altri_consumi_w_casa` | Altri Consumi adesso, in W. |
| `sensor.altri_consumi_kwh_casa` | Altri Consumi di oggi, in kWh. |
| `sensor.consumo_casa_kwh_oggi` | Consumo totale di oggi, in kWh. |
| `sensor.consumo_<nome>_kwh_oggi` | Consumo di oggi di ogni voce, in kWh. |
| `sensor.elettrodomestici_dettaglio_consumi` | Quante voci hanno superato la soglia oggi. |

Negli attributi del sensore di dettaglio trovi `lista_completa` (testo già pronto, dal consumo più alto), `voci` (nome, W, kWh e percentuale), `totale_casa_kwh` e `totale_casa_w`.

<a id="funziona"></a>

## ⚡ Come funziona

1. A ogni variazione dei sensori, e comunque ogni 30 secondi, il component somma l'energia usata da ogni voce.
2. **Altri Consumi** è il totale della casa meno la somma delle voci, mai sotto zero.
3. Se il sensore della casa non è disponibile, Altri Consumi in W diventa *Non disponibile* e quel tempo non viene conteggiato.
4. A mezzanotte tutti i kWh ripartono da zero.

> ℹ️ Se una presa va offline conta 0 W: finché non torna, il suo consumo finisce in Altri Consumi.

<a id="notifiche"></a>

## 🔔 Report serale (blueprint)

[![Importa blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FSalvatoreITA%2FCentro-Controllo-Consumi%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdomhouse%2Fdh_centro_controllo_consumi_report_serale.yaml)

Importa il blueprint e crea un'automazione. Ogni sera ricevi un messaggio così:

```text
⚡ Energia Dettaglio ⚡
Clima: 3.42 kWh (26.3%)
Server: 2.86 kWh (22.0%)
Altri Consumi: 2.31 kWh (17.8%)
Lavatrice: 1.14 kWh (8.8%)
Totale: 13.01 kWh
```

- **Orario invio**: di base 23:58. Deve essere prima di mezzanotte, quando i kWh si azzerano.
- **Consumo minimo per comparire**: nasconde le voci che hanno consumato poco o niente.
- **Percentuale, Altri Consumi e totale**: si possono togliere.
- **Dispositivi notifica push**: scegli dalla tendina i telefoni con l'app Home Assistant.
- **Altri servizi notifica push** *(facoltativo)*: gruppi notify, Telegram e simili, con o senza `notify.` davanti.

<a id="card"></a>

## 🎨 Card Lovelace dedicata

Per vedere tutto in plancia c'è la **[DomHouse Consumi Card](https://github.com/SalvatoreITA/domhouse-consumi-card)**. Si installa da HACS come repository personalizzato di tipo **Dashboard**.

[![Anteprima della DomHouse Consumi Card](https://raw.githubusercontent.com/SalvatoreITA/domhouse-consumi-card/main/images/preview.png)](https://github.com/SalvatoreITA/domhouse-consumi-card)

<a id="package"></a>

## 🔁 Passaggio dal package YAML

Se usi `pkg_appoggio_energia.yaml` di DomHouse.it, rimuovilo da `packages/` e **riavvia** prima di aggiungere l'integrazione: così gli entity_id si liberano e `sensor.altri_consumi_w_casa`, `sensor.altri_consumi_kwh_casa` e `sensor.elettrodomestici_dettaglio_consumi` restano gli stessi.

Se in **Strumenti per sviluppatori → Statistiche** compare un avviso su `sensor.altri_consumi_kwh_casa`, risolvilo da lì: è cambiato il tipo di contatore.

<a id="problemi"></a>

## 🔧 Problemi comuni

- **I kWh del primo giorno sono bassi**: il conteggio parte quando aggiungi la voce, dal giorno dopo è completo.
- **Altri Consumi è sempre 0**: la somma delle voci supera il totale. Controlla di non aver aggiunto due volte lo stesso carico, per esempio una presa e la linea del quadro che la alimenta.
- **Le entità finiscono con `_2`**: il vecchio package era ancora attivo. Toglilo, riavvia e rinomina le entità.
- **Il report non arriva**: controlla di aver scelto almeno un telefono o un servizio. Se hai rinominato il telefono in Home Assistant, scrivi il servizio a mano in *Altri servizi notifica push*.
- **I kWh non coincidono con quelli della presa**: sono calcolati dalla potenza, quindi dipendono da quanto spesso il sensore si aggiorna.

## ☕ Supporta il Progetto

Ogni piccolo supporto fa un'enorme differenza: mi aiuta a mantenere vivo l'entusiasmo e mi stimola a creare e condividere nuove soluzioni per la community. Grazie di cuore per il tuo aiuto! 🚀

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/salvatore_dh)

## 📄 Licenza

Distribuito con licenza [MIT](LICENSE).

## ❤️ Crediti
Sviluppato da [Salvatore Lentini - DomHouse.it](https://www.domhouse.it)
