"""Configuration : adresse d'un nœud Atom et jeton d'API."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import AtomApi, AtomAuthError, AtomConnectionError, AtomError, parse_version
from .const import (
    CONF_INTERVAL,
    CONF_TOKEN,
    CONF_URL,
    CONF_VERIFY_SSL,
    DEFAULT_INTERVAL,
    DOMAIN,
    MAX_INTERVAL,
    MIN_ATOM_VERSION,
    MIN_INTERVAL,
)


async def _probe(hass, url: str, token: str, verify_ssl: bool) -> dict[str, Any]:
    """Interroge /api/info et /api/health ; lève AtomError / ValueError('unsupported_version')."""
    api = AtomApi(async_get_clientsession(hass, verify_ssl=verify_ssl), url, token)
    info = await api.get("info")
    if parse_version(info.get("version", "")) < MIN_ATOM_VERSION:
        raise ValueError("unsupported_version")
    await api.get("health")  # vérifie aussi les droits du jeton
    return info


class AtomConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(entry: ConfigEntry) -> AtomOptionsFlow:
        return AtomOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            url = user_input[CONF_URL].strip().rstrip("/")
            if not url.startswith(("http://", "https://")):
                url = f"http://{url}"
            try:
                info = await _probe(self.hass, url, user_input[CONF_TOKEN].strip(), user_input[CONF_VERIFY_SSL])
            except AtomAuthError:
                errors["base"] = "invalid_auth"
            except AtomConnectionError:
                errors["base"] = "cannot_connect"
            except AtomError:
                errors["base"] = "unknown"
            except ValueError:
                errors["base"] = "unsupported_version"
            else:
                await self.async_set_unique_id(info["node_id"])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"Atom ({info['name']})",
                    data={CONF_URL: url, CONF_TOKEN: user_input[CONF_TOKEN].strip(), CONF_VERIFY_SSL: user_input[CONF_VERIFY_SSL]},
                )
        defaults = user_input or {}
        schema = vol.Schema(
            {
                vol.Required(CONF_URL, default=defaults.get(CONF_URL, "http://")): str,
                vol.Required(CONF_TOKEN, default=defaults.get(CONF_TOKEN, "")): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
                vol.Required(CONF_VERIFY_SSL, default=defaults.get(CONF_VERIFY_SSL, True)): bool,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()
            try:
                await _probe(self.hass, entry.data[CONF_URL], token, entry.data.get(CONF_VERIFY_SSL, True))
            except AtomAuthError:
                errors["base"] = "invalid_auth"
            except AtomConnectionError:
                errors["base"] = "cannot_connect"
            except (AtomError, ValueError):
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_TOKEN: token})
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_TOKEN): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))}),
            errors=errors,
            description_placeholders={"name": entry.title},
        )


class AtomOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data={CONF_INTERVAL: int(user_input[CONF_INTERVAL])})
        current = self.config_entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)
        schema = vol.Schema(
            {
                vol.Required(CONF_INTERVAL, default=current): NumberSelector(
                    NumberSelectorConfig(min=MIN_INTERVAL, max=MAX_INTERVAL, step=5, unit_of_measurement="s", mode=NumberSelectorMode.BOX)
                )
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
