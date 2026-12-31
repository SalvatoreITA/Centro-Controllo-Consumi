"""Sensori di Centro Controllo Consumi."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfEnergy, UnitOfPower
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import slugify

from . import ConsumiConfigEntry
from .const import (
    CONF_ICONA,
    CONF_ID,
    CONF_NOME,
    CONF_SENSORE,
    DEFAULT_ICONA,
    DOMAIN,
    EID_ALTRI_KWH,
    EID_ALTRI_W,
    EID_CASA_KWH,
    EID_DETTAGLIO,
    KEY_ALTRI,
    KEY_CASA,
    NOME_INTEGRAZIONE,
    PRODUTTORE,
    VERSIONE,
)
from .hub import ConsumiHub


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConsumiConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    hub = entry.runtime_data

    entita: list[SensorEntity] = [
        AltriConsumiPotenza(hub),
        EnergiaOggi(hub, KEY_ALTRI, "Altri Consumi Energia Oggi", EID_ALTRI_KWH, "mdi:flash"),
        EnergiaOggi(hub, KEY_CASA, "Consumo Casa Energia Oggi", EID_CASA_KWH, "mdi:home-lightning-bolt"),
    ]
    for voce in hub.voci:
        entita.append(
            EnergiaOggi(
                hub,
                voce[CONF_ID],
                f"{voce[CONF_NOME]} Energia Oggi",
                f"sensor.consumo_{slugify(voce[CONF_NOME])}_kwh_oggi",
                voce.get(CONF_ICONA) or DEFAULT_ICONA,
            )
        )
    entita.append(DettaglioConsumi(hub))

    # Pulizia: rimuovo dal registro le entità di voci eliminate
    registro = er.async_get(hass)
    validi = {e.unique_id for e in entita}
    for voce_reg in er.async_entries_for_config_entry(registro, entry.entry_id):
        if voce_reg.unique_id not in validi:
            registro.async_remove(voce_reg.entity_id)

    async_add_entities(entita)


class _Base(SensorEntity):
    _attr_should_poll = False
    _attr_has_entity_name = False

    def __init__(self, hub: ConsumiHub) -> None:
        self.hub = hub
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, hub.entry.entry_id)},
            name=NOME_INTEGRAZIONE,
            manufacturer=PRODUTTORE,
            model=NOME_INTEGRAZIONE,
            sw_version=VERSIONE,
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self.hub.async_add_listener(self._aggiorna))

    @callback
    def _aggiorna(self) -> None:
        self.async_write_ha_state()


class AltriConsumiPotenza(_Base):
    """Totale casa meno somma delle voci, in W (mai sotto zero)."""

    _attr_name = "Altri Consumi Potenza"
    _attr_icon = "mdi:flash"
    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_suggested_display_precision = 1

    def __init__(self, hub: ConsumiHub) -> None:
        super().__init__(hub)
        self._attr_unique_id = f"{hub.entry.entry_id}_altri_w"
        self.entity_id = EID_ALTRI_W

    @property
    def available(self) -> bool:
        return self.hub.potenza[KEY_ALTRI] is not None

    @property
    def native_value(self) -> float | None:
        valore = self.hub.potenza[KEY_ALTRI]
        return None if valore is None else round(valore, 1)


class EnergiaOggi(_Base, RestoreEntity):
    """Energia del giorno integrata dalla potenza, si azzera a mezzanotte."""

    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_suggested_display_precision = 2

    def __init__(
        self, hub: ConsumiHub, chiave: str, nome: str, entity_id: str, icona: str
    ) -> None:
        super().__init__(hub)
        self._chiave = chiave
        self._attr_name = nome
        self._attr_icon = icona
        self._attr_unique_id = f"{hub.entry.entry_id}_{chiave.strip('_')}_kwh"
        self.entity_id = entity_id

    async def async_added_to_hass(self) -> None:
        ultimo = await self.async_get_last_state()
        if ultimo is not None:
            try:
                valore = float(ultimo.state)
            except (TypeError, ValueError):
                valore = None
            if valore is not None:
                self.hub.ripristina(self._chiave, valore, ultimo.attributes.get("giorno"))
        await super().async_added_to_hass()

    @property
    def native_value(self) -> float:
        return round(self.hub.energia[self._chiave], 3)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attr: dict[str, Any] = {"giorno": self.hub.giorno.isoformat()}
        p = self.hub.potenza.get(self._chiave)
        if p is not None:
            attr["potenza_w"] = round(p, 1)
        return attr


class DettaglioConsumi(_Base):
    """Stato = numero di voci sopra soglia; lista completa negli attributi."""

    _attr_name = "Elettrodomestici Dettaglio Consumi"
    _attr_icon = "mdi:format-list-bulleted"
    # Attributi lunghi fuori dal database
    _unrecorded_attributes = frozenset({"lista_completa", "voci"})

    def __init__(self, hub: ConsumiHub) -> None:
        super().__init__(hub)
        self._attr_unique_id = f"{hub.entry.entry_id}_dettaglio"
        self.entity_id = EID_DETTAGLIO

    def _righe(self) -> list[dict[str, Any]]:
        hub = self.hub
        totale = hub.energia[KEY_CASA]
        righe = []
        voci = [(v[CONF_ID], v[CONF_NOME], v[CONF_SENSORE]) for v in hub.voci]
        voci.append((KEY_ALTRI, "Altri Consumi", EID_ALTRI_W))
        for chiave, nome, sorgente in voci:
            kwh = hub.energia[chiave]
            p = hub.potenza.get(chiave)
            righe.append(
                {
                    "nome": nome,
                    "sorgente": sorgente,
                    "potenza_w": None if p is None else round(p, 1),
                    "energia_kwh": round(kwh, 3),
                    "percentuale": round(kwh / totale * 100, 1) if totale > 0 else 0,
                    "altri": chiave == KEY_ALTRI,
                }
            )
        return righe  # ordine di configurazione (colori stabili nella card)

    @property
    def native_value(self) -> int:
        return sum(1 for r in self._righe() if r["energia_kwh"] > self.hub.soglia)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        righe = self._righe()
        attive = sorted(
            (r for r in righe if r["energia_kwh"] > self.hub.soglia),
            key=lambda r: r["energia_kwh"],
            reverse=True,
        )
        lista = (
            "\n".join(f"{r['nome']}: {r['energia_kwh']:.2f} kWh" for r in attive)
            if attive
            else "Nessun Consumo Rilevato"
        )
        return {
            "lista_completa": lista,
            "voci": righe,
            "totale_casa_kwh": round(self.hub.energia[KEY_CASA], 3),
            "totale_casa_w": (
                None
                if self.hub.potenza[KEY_CASA] is None
                else round(self.hub.potenza[KEY_CASA], 1)
            ),
            "soglia_kwh": self.hub.soglia,
        }
