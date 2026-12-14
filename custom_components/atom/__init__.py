"""Intégration Atom : métriques, actions et cartes Lovelace pour un cluster de résolveurs DNS Atom."""
from __future__ import annotations

import logging
import os
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import AtomApi, AtomError
from .const import (
    CARDS_FILE,
    CARDS_URL,
    CONF_INTERVAL,
    CONF_TOKEN,
    CONF_URL,
    CONF_VERIFY_SSL,
    DEFAULT_INTERVAL,
    DOMAIN,
    PLATFORMS,
)
from .coordinator import AtomCoordinator

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


def _coordinator(hass: HomeAssistant) -> AtomCoordinator:
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            return entry.runtime_data
    raise ServiceValidationError("Atom n'est pas configuré ou n'est pas joignable")


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Une seule fois : cartes Lovelace, services et commandes pour les cartes."""
    cards_dir = os.path.join(os.path.dirname(__file__), "www")
    await hass.http.async_register_static_paths([StaticPathConfig(CARDS_URL, cards_dir, cache_headers=False)])
    # ?v= : sans cela le navigateur garde l'ancien JS après une mise à jour.
    version = int(await hass.async_add_executor_job(os.path.getmtime, os.path.join(cards_dir, CARDS_FILE)))
    add_extra_js_url(hass, f"{CARDS_URL}/{CARDS_FILE}?v={version}")

    async def pause(call: ServiceCall) -> None:
        c = _coordinator(hass)
        try:
            await c.api.pause(call.data["minutes"])
        except AtomError as err:
            raise HomeAssistantError(f"Atom : {err}") from err
        await c.refresh_after_action()

    async def allow_domain(call: ServiceCall) -> None:
        c = _coordinator(hass)
        try:
            await c.api.allow_domain(call.data["domain"], call.data["minutes"])
        except AtomError as err:
            raise HomeAssistantError(f"Atom : {err}") from err
        await c.refresh_after_action()

    hass.services.async_register(
        DOMAIN, "pause", pause, vol.Schema({vol.Optional("minutes", default=30): vol.All(vol.Coerce(int), vol.Range(min=1, max=1440))})
    )
    hass.services.async_register(
        DOMAIN,
        "allow_domain",
        allow_domain,
        vol.Schema(
            {
                vol.Required("domain"): cv.string,
                vol.Optional("minutes", default=60): vol.All(vol.Coerce(int), vol.Range(min=1, max=43200)),
            }
        ),
    )
    websocket_api.async_register_command(hass, ws_log)
    websocket_api.async_register_command(hass, ws_clients)
    websocket_api.async_register_command(hass, ws_check)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    session = async_get_clientsession(hass, verify_ssl=entry.data.get(CONF_VERIFY_SSL, True))
    api = AtomApi(session, entry.data[CONF_URL], entry.data[CONF_TOKEN])
    coordinator = AtomCoordinator(hass, entry, api, entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL))
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


# ---- commandes pour les cartes -----------------------------------------------


def _client_names(c: AtomCoordinator) -> dict[str, str]:
    names: dict[str, str] = {}
    for cl in c.data["clients"].get("clients", []):
        if cl.get("id"):
            for ip in cl.get("ips", []) + cl.get("ids", []):
                names.setdefault(ip, cl["name"])
    return names


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "atom/log",
        vol.Optional("limit", default=10): vol.All(int, vol.Range(min=1, max=100)),
        vol.Optional("status", default=""): vol.In(["", "blocked", "allowed", "rewritten", "zone", "cached", "error"]),
    }
)
@websocket_api.async_response
async def ws_log(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Dernières requêtes DNS (réservé aux administrateurs : c'est un historique de navigation)."""
    try:
        c = _coordinator(hass)
        rows = await c.api.log(msg["limit"], msg["status"])
    except (AtomError, HomeAssistantError) as err:
        connection.send_error(msg["id"], "atom_error", str(err))
        return
    names = _client_names(c)
    node_names = c.data["stats"].get("node_names", {})
    connection.send_result(
        msg["id"],
        [
            {
                "ts": r["ts"], "name": r["name"], "qtype": r["qtype"], "client": r["client"],
                "client_name": names.get(r["client"]), "node": node_names.get(r["node"], r["node"]),
                "result": r["result"], "cached": r.get("cached", False), "reason": r.get("reason", ""), "list": r.get("list", ""),
            }
            for r in rows
        ],
    )


@websocket_api.websocket_command({vol.Required("type"): "atom/clients"})
@websocket_api.async_response
async def ws_clients(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Clients et groupes enregistrés, avec l'interrupteur HA qui les commande."""
    try:
        c = _coordinator(hass)
    except HomeAssistantError as err:
        connection.send_error(msg["id"], "atom_error", str(err))
        return
    reg = er.async_get(hass)

    def row(kind: str, r: dict[str, Any]) -> dict[str, Any]:
        eid = reg.async_get_entity_id("switch", DOMAIN, f"{c.uid}_internet_{kind}_{r['id']}")
        return {
            "id": r["id"], "name": r["name"], "group": r.get("group", ""), "queries": r.get("queries", 0),
            "blocked": r.get("blocked", 0), "block_internet": r.get("block_internet", False),
            "block_lan": r.get("block_lan", False), "block_until": r.get("block_until"),
            "members": r.get("members"), "entity_id": eid,
        }

    data = c.data["clients"]
    groups = {g["id"]: g["name"] for g in data.get("groups", [])}
    out_clients = [row("clients", r) for r in data.get("clients", []) if r.get("id")]
    for r in out_clients:
        r["group_name"] = groups.get(r["group"])
    connection.send_result(msg["id"], {"clients": out_clients, "groups": [row("groups", g) for g in data.get("groups", [])]})


@websocket_api.websocket_command(
    {vol.Required("type"): "atom/check", vol.Required("domain"): cv.string}
)
@websocket_api.async_response
async def ws_check(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Que ferait Atom de ce domaine ? (règle et liste responsables)"""
    try:
        res = await _coordinator(hass).api.check(msg["domain"])
    except (AtomError, HomeAssistantError) as err:
        connection.send_error(msg["id"], "atom_error", str(err))
        return
    connection.send_result(msg["id"], res)
