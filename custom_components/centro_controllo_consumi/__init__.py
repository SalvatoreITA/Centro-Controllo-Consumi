"""Centro Controllo Consumi - DomHouse.it.

Ripartizione dei consumi di casa: residuo "Altri consumi" in W e kWh
giornalieri calcolati dai sensori di potenza.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import PLATFORMS
from .hub import ConsumiHub

type ConsumiConfigEntry = ConfigEntry[ConsumiHub]


async def async_setup_entry(hass: HomeAssistant, entry: ConsumiConfigEntry) -> bool:
    hub = ConsumiHub(hass, entry)
    entry.runtime_data = hub

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    hub.async_start()
    entry.async_on_unload(hub.async_stop)
    entry.async_on_unload(entry.add_update_listener(_aggiorna_opzioni))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConsumiConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _aggiorna_opzioni(hass: HomeAssistant, entry: ConsumiConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
