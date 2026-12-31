"""Config flow e opzioni di Centro Controllo Consumi."""

from __future__ import annotations

from typing import Any
import uuid

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_ICONA,
    CONF_ID,
    CONF_NOME,
    CONF_SENSORE,
    CONF_SENSORE_PRINCIPALE,
    CONF_SENSORI,
    CONF_SOGLIA,
    CONF_VOCE,
    CONF_VOCI,
    DEFAULT_ICONA,
    DEFAULT_SOGLIA,
    DOMAIN,
    NOME_INTEGRAZIONE,
)


def _sel_sensore(multiplo: bool = False) -> selector.EntitySelector:
    return selector.EntitySelector(
        selector.EntitySelectorConfig(domain="sensor", multiple=multiplo)
    )


_SEL_SOGLIA = selector.NumberSelector(
    selector.NumberSelectorConfig(
        min=0,
        max=10,
        step=0.01,
        mode=selector.NumberSelectorMode.BOX,
        unit_of_measurement="kWh",
    )
)


class ConsumiConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        if user_input is not None:
            return self.async_create_entry(
                title=NOME_INTEGRAZIONE,
                data={},
                options={
                    CONF_SENSORE_PRINCIPALE: user_input[CONF_SENSORE_PRINCIPALE],
                    CONF_SOGLIA: user_input[CONF_SOGLIA],
                    CONF_VOCI: [],
                },
            )

        schema = vol.Schema(
            {
                vol.Required(CONF_SENSORE_PRINCIPALE): _sel_sensore(),
                vol.Required(CONF_SOGLIA, default=DEFAULT_SOGLIA): _SEL_SOGLIA,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        return ConsumiOptionsFlow()


class ConsumiOptionsFlow(config_entries.OptionsFlow):
    def __init__(self) -> None:
        self._voci: list[dict[str, Any]] | None = None
        self._id_modifica: str | None = None

    # ---------------------------------------------------------------- utili
    @property
    def voci(self) -> list[dict[str, Any]]:
        if self._voci is None:
            self._voci = [dict(v) for v in self.config_entry.options.get(CONF_VOCI, [])]
        return self._voci

    def _opzioni(self) -> dict[str, Any]:
        return {**self.config_entry.data, **self.config_entry.options}

    def _nome_default(self, entity_id: str) -> str:
        stato = self.hass.states.get(entity_id)
        return stato.name if stato else entity_id

    def _gia_presente(self, entity_id: str, escludi: str | None = None) -> bool:
        if entity_id == self._opzioni().get(CONF_SENSORE_PRINCIPALE):
            return True
        return any(
            v[CONF_SENSORE] == entity_id and v[CONF_ID] != escludi for v in self.voci
        )

    def _salva(self, **extra: Any):
        return self.async_create_entry(
            data={**self.config_entry.options, **extra, CONF_VOCI: self.voci}
        )

    def _opzioni_voci(self) -> list[selector.SelectOptionDict]:
        return [
            selector.SelectOptionDict(value=v[CONF_ID], label=f"{v[CONF_NOME]} ({v[CONF_SENSORE]})")
            for v in self.voci
        ]

    # ----------------------------------------------------------------- menu
    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        return self.async_show_menu(
            step_id="init",
            menu_options=[
                "aggiungi",
                "aggiungi_multiplo",
                "modifica",
                "rimuovi",
                "impostazioni",
            ],
        )

    # ------------------------------------------------------------- aggiungi
    async def async_step_aggiungi(self, user_input: dict[str, Any] | None = None):
        errori: dict[str, str] = {}
        if user_input is not None:
            eid = user_input[CONF_SENSORE]
            if self._gia_presente(eid):
                errori[CONF_SENSORE] = "gia_presente"
            else:
                self.voci.append(
                    {
                        CONF_ID: uuid.uuid4().hex[:8],
                        CONF_NOME: (user_input.get(CONF_NOME) or self._nome_default(eid)).strip(),
                        CONF_SENSORE: eid,
                        CONF_ICONA: user_input.get(CONF_ICONA) or DEFAULT_ICONA,
                    }
                )
                return self._salva()

        schema = vol.Schema(
            {
                vol.Required(CONF_SENSORE): _sel_sensore(),
                vol.Optional(CONF_NOME): selector.TextSelector(),
                vol.Optional(CONF_ICONA): selector.IconSelector(),
            }
        )
        return self.async_show_form(
            step_id="aggiungi",
            data_schema=self.add_suggested_values_to_schema(schema, user_input or {}),
            errors=errori,
        )

    async def async_step_aggiungi_multiplo(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            for eid in user_input.get(CONF_SENSORI, []):
                if self._gia_presente(eid):
                    continue
                self.voci.append(
                    {
                        CONF_ID: uuid.uuid4().hex[:8],
                        CONF_NOME: self._nome_default(eid),
                        CONF_SENSORE: eid,
                        CONF_ICONA: DEFAULT_ICONA,
                    }
                )
            return self._salva()

        schema = vol.Schema({vol.Required(CONF_SENSORI): _sel_sensore(multiplo=True)})
        return self.async_show_form(step_id="aggiungi_multiplo", data_schema=schema)

    # ------------------------------------------------------------- modifica
    async def async_step_modifica(self, user_input: dict[str, Any] | None = None):
        if not self.voci:
            return self.async_abort(reason="nessuna_voce")
        if user_input is not None:
            self._id_modifica = user_input[CONF_VOCE]
            return await self.async_step_modifica_voce()

        schema = vol.Schema(
            {
                vol.Required(CONF_VOCE): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=self._opzioni_voci())
                )
            }
        )
        return self.async_show_form(step_id="modifica", data_schema=schema)

    async def async_step_modifica_voce(self, user_input: dict[str, Any] | None = None):
        voce = next(v for v in self.voci if v[CONF_ID] == self._id_modifica)
        errori: dict[str, str] = {}

        if user_input is not None:
            eid = user_input[CONF_SENSORE]
            if self._gia_presente(eid, escludi=voce[CONF_ID]):
                errori[CONF_SENSORE] = "gia_presente"
            else:
                voce[CONF_SENSORE] = eid
                voce[CONF_NOME] = (user_input.get(CONF_NOME) or self._nome_default(eid)).strip()
                voce[CONF_ICONA] = user_input.get(CONF_ICONA) or DEFAULT_ICONA
                return self._salva()

        schema = vol.Schema(
            {
                vol.Required(CONF_SENSORE): _sel_sensore(),
                vol.Optional(CONF_NOME): selector.TextSelector(),
                vol.Optional(CONF_ICONA): selector.IconSelector(),
            }
        )
        return self.async_show_form(
            step_id="modifica_voce",
            data_schema=self.add_suggested_values_to_schema(schema, user_input or voce),
            errors=errori,
            description_placeholders={"nome": voce[CONF_NOME]},
        )

    # -------------------------------------------------------------- rimuovi
    async def async_step_rimuovi(self, user_input: dict[str, Any] | None = None):
        if not self.voci:
            return self.async_abort(reason="nessuna_voce")
        if user_input is not None:
            da_togliere = set(user_input.get(CONF_VOCI, []))
            self._voci = [v for v in self.voci if v[CONF_ID] not in da_togliere]
            return self._salva()

        schema = vol.Schema(
            {
                vol.Required(CONF_VOCI): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=self._opzioni_voci(),
                        multiple=True,
                        mode=selector.SelectSelectorMode.LIST,
                    )
                )
            }
        )
        return self.async_show_form(step_id="rimuovi", data_schema=schema)

    # --------------------------------------------------------- impostazioni
    async def async_step_impostazioni(self, user_input: dict[str, Any] | None = None):
        errori: dict[str, str] = {}
        if user_input is not None:
            principale = user_input[CONF_SENSORE_PRINCIPALE]
            if any(v[CONF_SENSORE] == principale for v in self.voci):
                errori[CONF_SENSORE_PRINCIPALE] = "principale_in_voci"
            else:
                return self._salva(
                    **{
                        CONF_SENSORE_PRINCIPALE: principale,
                        CONF_SOGLIA: user_input[CONF_SOGLIA],
                    }
                )

        opts = self._opzioni()
        schema = vol.Schema(
            {
                vol.Required(CONF_SENSORE_PRINCIPALE): _sel_sensore(),
                vol.Required(CONF_SOGLIA): _SEL_SOGLIA,
            }
        )
        return self.async_show_form(
            step_id="impostazioni",
            data_schema=self.add_suggested_values_to_schema(
                schema,
                user_input
                or {
                    CONF_SENSORE_PRINCIPALE: opts.get(CONF_SENSORE_PRINCIPALE),
                    CONF_SOGLIA: opts.get(CONF_SOGLIA, DEFAULT_SOGLIA),
                },
            ),
            errors=errori,
        )
