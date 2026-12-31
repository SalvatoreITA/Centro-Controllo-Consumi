"""Costanti per Centro Controllo Consumi (DomHouse.it)."""

DOMAIN = "centro_controllo_consumi"
NOME_INTEGRAZIONE = "Centro Controllo Consumi"
VERSIONE = "1.0.0"
PRODUTTORE = "DomHouse.it"

PLATFORMS = ["sensor"]

# Opzioni
CONF_SENSORE_PRINCIPALE = "sensore_principale"
CONF_SOGLIA = "soglia_kwh"
CONF_VOCI = "voci"

# Campi di una voce
CONF_ID = "id"
CONF_NOME = "nome"
CONF_SENSORE = "sensore"
CONF_SENSORI = "sensori"
CONF_ICONA = "icona"
CONF_VOCE = "voce"

DEFAULT_SOGLIA = 0.1
DEFAULT_ICONA = "mdi:power-plug"

# Chiavi interne del calcolo
KEY_CASA = "__casa__"
KEY_ALTRI = "__altri__"

# Integrazione
INTERVALLO_TICK = 30  # s: integra anche se i sensori non cambiano
MAX_DT = 300  # s: oltre questo buco non si integra (riavvii, blocchi)
DEBOUNCE_NOTIFICA = 2  # s: limita le scritture di stato

# Entity_id compatibili col vecchio pkg_appoggio_energia
EID_ALTRI_W = "sensor.altri_consumi_w_casa"
EID_ALTRI_KWH = "sensor.altri_consumi_kwh_casa"
EID_CASA_KWH = "sensor.consumo_casa_kwh_oggi"
EID_DETTAGLIO = "sensor.elettrodomestici_dettaglio_consumi"
