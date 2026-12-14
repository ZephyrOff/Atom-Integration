"""Interrupteurs : filtrage, et accès Internet de chaque client ou groupe."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

import voluptuous as vol
from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_platform
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import slugify

from .api import AtomError
from .coordinator import AtomCoordinator, block_is_live
from .entity import AtomEntity, setup_dynamic


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: AtomCoordinator = entry.runtime_data
    async_add_entities([AtomFilteringSwitch(coordinator)])

    def access(data: dict[str, Any]):
        for kind, rows in (("clients", data["clients"].get("clients", [])), ("groups", data["clients"].get("groups", []))):
            for r in rows:
                if r.get("id"):  # un appareil non enregistré n'a pas d'identifiant : pas d'interrupteur
                    yield f"{kind}:{r['id']}", (lambda kind=kind, r=r: [AtomAccessSwitch(coordinator, kind, r["id"])])

    setup_dynamic(entry, coordinator, async_add_entities, access)

    platform = entity_platform.async_get_current_platform()
    platform.async_register_entity_service(
        "block_client",
        {
            vol.Optional("minutes"): vol.All(vol.Coerce(int), vol.Range(min=1, max=10080)),
            vol.Optional("internet", default=True): cv.boolean,
            vol.Optional("lan", default=False): cv.boolean,
        },
        "async_block",
    )
    platform.async_register_entity_service("unblock_client", {}, "async_unblock")
    platform.async_register_entity_service(
        "suspend_filters", {vol.Required("minutes"): vol.All(vol.Coerce(int), vol.Range(min=1, max=10080))}, "async_suspend_filters"
    )
    platform.async_register_entity_service("resume_filters", {}, "async_resume_filters")


class AtomFilteringSwitch(AtomEntity, SwitchEntity):
    _attr_name = "Filtrage"
    _attr_icon = "mdi:shield"

    def __init__(self, coordinator: AtomCoordinator) -> None:
        super().__init__(coordinator, "filtering_switch", "switch.atom_filtering")

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.data["info"].get("filtering_enabled"))

    async def _set(self, value: bool) -> None:
        try:
            await self.coordinator.api.set_filtering(value)
        except AtomError as err:
            raise HomeAssistantError(f"Atom : {err}") from err
        await self.coordinator.refresh_after_action()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(False)

    async def async_block(self, **kwargs: Any) -> None:
        raise ServiceValidationError("atom.block_client s'applique aux interrupteurs de clients ou de groupes")

    async_unblock = async_block
    async_suspend_filters = async_block
    async_resume_filters = async_block


class AtomAccessSwitch(SwitchEntity):
    """Internet autorisé (activé) ou coupé (désactivé) pour un client ou un groupe."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_icon = "mdi:web"
    _unrecorded_attributes = frozenset({"ips"})

    def __init__(self, coordinator: AtomCoordinator, kind: str, ident: str) -> None:
        self.coordinator = coordinator
        self._kind = kind
        self._ident = ident
        item = self._item() or {"name": ident}
        slug = slugify(item["name"]) or ident
        self._attr_unique_id = f"{coordinator.uid}_internet_{kind}_{ident}"
        self.entity_id = f"switch.atom_internet_{'group_' if kind == 'groups' else ''}{slug}"
        self._attr_name = f"Internet : {item['name']}" + (" (groupe)" if kind == "groups" else "")

    def _item(self) -> dict[str, Any] | None:
        return next((r for r in self.coordinator.data["clients"].get(self._kind, []) if r.get("id") == self._ident), None)

    @property
    def device_info(self) -> DeviceInfo:
        return self.coordinator.main_device()

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and self._item() is not None

    @property
    def is_on(self) -> bool:
        item = self._item() or {}
        return not (item.get("block_internet") and block_is_live(item))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        item = self._item() or {}
        live = block_is_live(item)
        until = item.get("block_until")
        return {
            "atom_client_id": self._ident,
            "atom_kind": "group" if self._kind == "groups" else "client",
            "name": item.get("name"),
            "group": item.get("group") or None,
            "lan_blocked": bool(item.get("block_lan") and live),
            "blocked_until": datetime.fromtimestamp(until / 1000, tz=timezone.utc).isoformat() if until and live else None,
            "queries": item.get("queries"),
            "blocked": item.get("blocked"),
            "ips": item.get("ips"),
            "filters_suspended_until": datetime.fromtimestamp(bp / 1000, tz=timezone.utc).isoformat() if (bp := item.get("filter_bypass_until")) and bp > time.time() * 1000 else None,
        }

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.coordinator.async_add_listener(self.async_write_ha_state))

    async def _apply(
        self, internet: bool | None = None, lan: bool | None = None, minutes: int | None = None, bypass: int | None | bool = False
    ) -> None:
        item = self._item()
        if item is None:
            raise HomeAssistantError("Atom : client introuvable")
        live = block_is_live(item)
        cur_i = bool(item.get("block_internet") and live)
        cur_l = bool(item.get("block_lan") and live)
        new_i = cur_i if internet is None else internet
        new_l = cur_l if lan is None else lan
        until = int(time.time() * 1000 + minutes * 60_000) if (new_i or new_l) and minutes else None
        if self._kind == "groups":
            body = {"name": item["name"], "description": item.get("description", "")}
        else:
            body = {"name": item["name"], "ids": item["ids"], "group": item.get("group", ""), "notes": item.get("notes", "")}
        # La suspension des filtres est conservée telle quelle, sauf demande explicite (bypass = minutes ou None).
        bypass_until = item.get("filter_bypass_until") if bypass is False else (int(time.time() * 1000 + bypass * 60_000) if bypass else None)
        body.update({"block_internet": new_i, "block_lan": new_l, "block_until": until, "filter_bypass_until": bypass_until})
        try:
            await self.coordinator.api.set_access(self._kind, self._ident, body)
        except AtomError as err:
            raise HomeAssistantError(f"Atom : {err}") from err
        await self.coordinator.refresh_after_action()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._apply(internet=False)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._apply(internet=True)

    async def async_block(self, minutes: int | None = None, internet: bool = True, lan: bool = False) -> None:
        await self._apply(internet=internet, lan=lan, minutes=minutes)

    async def async_unblock(self) -> None:
        await self._apply(internet=False, lan=False)

    async def async_suspend_filters(self, minutes: int) -> None:
        await self._apply(bypass=minutes)

    async def async_resume_filters(self) -> None:
        await self._apply(bypass=None)
