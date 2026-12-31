"""Motore di calcolo: residuo W e integrazione kWh giornaliera."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfPower,
)
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ID,
    CONF_SENSORE,
    CONF_SENSORE_PRINCIPALE,
    CONF_SOGLIA,
    CONF_VOCI,
    DEBOUNCE_NOTIFICA,
    DEFAULT_SOGLIA,
    INTERVALLO_TICK,
    KEY_ALTRI,
    KEY_CASA,
    MAX_DT,
)

_LOGGER = logging.getLogger(__name__)


class ConsumiHub:
    """Legge le potenze, calcola il residuo e integra l'energia del giorno."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        opts = {**entry.data, **entry.options}
        self.sensore_principale: str = opts[CONF_SENSORE_PRINCIPALE]
        self.soglia: float = float(opts.get(CONF_SOGLIA, DEFAULT_SOGLIA))
        self.voci: list[dict] = [dict(v) for v in opts.get(CONF_VOCI, [])]

        chiavi = [KEY_CASA, KEY_ALTRI, *(v[CONF_ID] for v in self.voci)]
        self.energia: dict[str, float] = {k: 0.0 for k in chiavi}
        self.potenza: dict[str, float | None] = {k: None for k in chiavi}

        self.giorno = dt_util.now().date()
        self._ultimo_ts: datetime | None = None
        self._listeners: list[CALLBACK_TYPE] = []
        self._unsubs: list[CALLBACK_TYPE] = []
        self._notifica_unsub: CALLBACK_TYPE | None = None

    # ------------------------------------------------------------------ avvio
    @callback
    def async_start(self) -> None:
        entita = [self.sensore_principale, *(v[CONF_SENSORE] for v in self.voci)]
        self._unsubs.append(
            async_track_state_change_event(self.hass, entita, self._evento)
        )
        self._unsubs.append(
            async_track_time_interval(
                self.hass, self._tick, timedelta(seconds=INTERVALLO_TICK)
            )
        )
        self._unsubs.append(
            async_track_time_change(
                self.hass, self._tick, hour=0, minute=0, second=0
            )
        )
        self._aggiorna_potenze()
        self._ultimo_ts = dt_util.utcnow()
        self._notifica()

    @callback
    def async_stop(self) -> None:
        # Chiudo l'ultimo pezzo di integrazione prima di fermarmi
        self._integra(dt_util.utcnow())
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._notifica_unsub:
            self._notifica_unsub()
            self._notifica_unsub = None

    # -------------------------------------------------------------- listener
    @callback
    def async_add_listener(self, cb: CALLBACK_TYPE) -> Callable[[], None]:
        self._listeners.append(cb)

        @callback
        def _rimuovi() -> None:
            if cb in self._listeners:
                self._listeners.remove(cb)

        return _rimuovi

    @callback
    def _notifica(self) -> None:
        for cb in list(self._listeners):
            cb()

    @callback
    def _programma_notifica(self) -> None:
        if self._notifica_unsub is None:
            self._notifica_unsub = async_call_later(
                self.hass, DEBOUNCE_NOTIFICA, self._notifica_debounce
            )

    @callback
    def _notifica_debounce(self, _now: datetime) -> None:
        self._notifica_unsub = None
        self._notifica()

    # ---------------------------------------------------------------- restore
    @callback
    def ripristina(self, chiave: str, valore: float, giorno: str | None) -> None:
        """Riprende il valore di oggi dopo un riavvio (se è ancora lo stesso giorno)."""
        if chiave in self.energia and giorno == self.giorno.isoformat():
            self.energia[chiave] += valore

    # ----------------------------------------------------------------- calcolo
    def _leggi(self, entity_id: str) -> float | None:
        stato = self.hass.states.get(entity_id)
        if stato is None or stato.state in (STATE_UNKNOWN, STATE_UNAVAILABLE, ""):
            return None
        try:
            valore = float(stato.state)
        except (TypeError, ValueError):
            return None
        unita = stato.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
        if unita == UnitOfPower.KILO_WATT:
            valore *= 1000
        elif unita == "mW":
            valore /= 1000
        return valore

    def _aggiorna_potenze(self) -> None:
        casa = self._leggi(self.sensore_principale)
        somma = 0.0
        for voce in self.voci:
            p = self._leggi(voce[CONF_SENSORE])
            self.potenza[voce[CONF_ID]] = p
            somma += max(p or 0.0, 0.0)
        self.potenza[KEY_CASA] = casa
        self.potenza[KEY_ALTRI] = None if casa is None else max(0.0, casa - somma)

    def _integra(self, adesso: datetime) -> None:
        """Integrazione 'left': la potenza precedente per il tempo trascorso."""
        if self._ultimo_ts is not None:
            dt = (adesso - self._ultimo_ts).total_seconds()
            if 0 < dt <= MAX_DT:
                for chiave, p in self.potenza.items():
                    if p is not None and p > 0:
                        self.energia[chiave] += p * dt / 3_600_000
        self._ultimo_ts = adesso

        oggi = dt_util.as_local(adesso).date()
        if oggi != self.giorno:
            _LOGGER.debug("Nuovo giorno %s: azzero i contatori", oggi)
            self.giorno = oggi
            for chiave in self.energia:
                self.energia[chiave] = 0.0

    @callback
    def _evento(self, _event: Event) -> None:
        self._integra(dt_util.utcnow())
        self._aggiorna_potenze()
        self._programma_notifica()

    @callback
    def _tick(self, _now: datetime) -> None:
        self._integra(dt_util.utcnow())
        self._aggiorna_potenze()
        self._notifica()

    # ------------------------------------------------------------------ utili
    def nome_voce(self, chiave: str) -> str:
        for voce in self.voci:
            if voce[CONF_ID] == chiave:
                return voce["nome"]
        return chiave
