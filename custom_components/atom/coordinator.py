"""Mise à jour périodique des données d'Atom (un seul appel groupé par cycle)."""
from __future__ import annotations

import asyncio
import logging
import re
import time
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import AtomApi, AtomAuthError, AtomError
from .const import DOMAIN, EVENT_PROBLEM

_LOGGER = logging.getLogger(__name__)


def block_is_live(item: dict[str, Any], now_ms: float | None = None) -> bool:
    """Le blocage d'un client ou groupe est-il en vigueur (pas expiré) ?"""
    until = item.get("block_until")
    return not until or until > (now_ms if now_ms is not None else time.time() * 1000)


class AtomCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Interroge le nœud Atom configuré ; les autres nœuds du cluster arrivent par /api/health."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: AtomApi, interval: int) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, config_entry=entry, update_interval=timedelta(seconds=interval))
        self.api = api
        self.uid: str = entry.unique_id or entry.entry_id
        self._seen_problems: set[tuple[str, str, str]] | None = None

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            data = await self.api.fetch_all()
        except AtomAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except AtomError as err:
            raise UpdateFailed(f"Atom injoignable : {err}") from err
        self._announce_new_problems(data)
        return data

    def _announce_new_problems(self, data: dict[str, Any]) -> None:
        """Un événement `atom_problem` par alerte de santé qui apparaît (pas au premier cycle)."""
        probs = data["health"].get("problems", [])
        keys = {(p["level"], p["scope"], re.sub(r"\d+", "#", p["text"])) for p in probs}
        if self._seen_problems is not None:
            for p in probs:
                key = (p["level"], p["scope"], re.sub(r"\d+", "#", p["text"]))
                if key not in self._seen_problems:
                    self.hass.bus.async_fire(EVENT_PROBLEM, {"level": p["level"], "scope": p["scope"], "text": p["text"]})
        self._seen_problems = keys

    # ---- accès pratiques -----------------------------------------------

    @property
    def node_name(self) -> str:
        return self.data["info"].get("name") or "atom"

    def main_device(self) -> DeviceInfo:
        info = self.data["info"]
        return DeviceInfo(
            identifiers={(DOMAIN, self.uid)},
            name=f"Atom {self.node_name}",
            manufacturer="Atom",
            model="Résolveur DNS filtrant",
            sw_version=info.get("version"),
            configuration_url=self.api.base_url,
        )

    def node_device(self, peer: dict[str, Any]) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, f"{self.uid}_node_{peer['id']}")},
            name=f"Atom {peer['name']}",
            manufacturer="Atom",
            model="Résolveur DNS filtrant",
            sw_version=peer.get("version") or None,
            via_device=(DOMAIN, self.uid),
            configuration_url=peer.get("url") or None,
        )

    def peers(self) -> list[dict[str, Any]]:
        return self.data["health"].get("peers", [])

    def versions(self) -> dict[str, str]:
        """Version de chaque nœud joignable (ce nœud compris)."""
        out = {self.node_name: self.data["info"].get("version", "")}
        for p in self.peers():
            if p.get("ok"):
                out[p["name"]] = p.get("version") or ""
        return out

    async def refresh_after_action(self) -> None:
        """Relit l'état après une action. Atom recalcule son moteur une fraction de seconde après
        une modification : relire tout de suite renverrait l'ancien état."""
        await asyncio.sleep(1)
        await self.async_refresh()
