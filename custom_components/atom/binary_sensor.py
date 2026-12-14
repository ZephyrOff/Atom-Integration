"""Capteurs binaires : DNS, filtrage, versions, état de chaque nœud et upstream."""
from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import slugify

from .api import parse_version
from .coordinator import AtomCoordinator
from .entity import AtomEntity, setup_dynamic


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: AtomCoordinator = entry.runtime_data
    async_add_entities([AtomDns(coordinator), AtomFiltering(coordinator), AtomVersionMismatch(coordinator)])

    def nodes(data: dict[str, Any]):
        for p in data["health"].get("peers", []):
            yield f"node:{p['id']}", (lambda p=p: [AtomNodeConnectivity(coordinator, p["id"])])

    def upstreams(data: dict[str, Any]):
        for u in data["upstreams"]:
            yield f"up:{u['id']}", (lambda u=u: [AtomUpstreamConnectivity(coordinator, u["id"])])

    setup_dynamic(entry, coordinator, async_add_entities, nodes)
    setup_dynamic(entry, coordinator, async_add_entities, upstreams)


class AtomDns(AtomEntity, BinarySensorEntity):
    _attr_name = "Serveur DNS"
    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(self, coordinator: AtomCoordinator) -> None:
        super().__init__(coordinator, "dns", "binary_sensor.atom_dns")

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.data["info"].get("dns_ok"))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"error": self.coordinator.data["info"].get("dns_error") or None, "listen": self.coordinator.data["info"].get("dns_listen")}


class AtomFiltering(AtomEntity, BinarySensorEntity):
    """Le filtrage s'applique réellement : activé et pas en pause."""

    _attr_name = "Filtrage en cours"
    _attr_icon = "mdi:shield-check"

    def __init__(self, coordinator: AtomCoordinator) -> None:
        super().__init__(coordinator, "filtering", "binary_sensor.atom_filtering")

    @property
    def is_on(self) -> bool:
        info = self.coordinator.data["info"]
        return bool(info.get("filtering_enabled")) and not info.get("paused_until")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        info = self.coordinator.data["info"]
        return {"enabled": info.get("filtering_enabled"), "paused": bool(info.get("paused_until"))}


class AtomVersionMismatch(AtomEntity, BinarySensorEntity):
    _attr_name = "Versions différentes"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: AtomCoordinator) -> None:
        super().__init__(coordinator, "version_mismatch", "binary_sensor.atom_version_mismatch")

    @property
    def is_on(self) -> bool:
        return len({parse_version(v) if v else () for v in self.coordinator.versions().values()}) > 1

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"versions": self.coordinator.versions()}


class AtomNodeConnectivity(BinarySensorEntity):
    """Un autre nœud du cluster répond-il à ce nœud ?"""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_name = "Connectivité"

    def __init__(self, coordinator: AtomCoordinator, peer_id: str) -> None:
        self.coordinator = coordinator
        self._peer_id = peer_id
        peer = self._peer() or {"name": peer_id}
        self._attr_unique_id = f"{coordinator.uid}_node_{peer_id}_connectivity"
        self.entity_id = f"binary_sensor.{slugify(peer['name'])}_connectivity"

    def _peer(self) -> dict[str, Any] | None:
        return next((p for p in self.coordinator.peers() if p["id"] == self._peer_id), None)

    @property
    def device_info(self) -> DeviceInfo:
        return self.coordinator.node_device(self._peer() or {"id": self._peer_id, "name": self._peer_id})

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and self._peer() is not None

    @property
    def is_on(self) -> bool:
        p = self._peer()
        return bool(p and p.get("ok"))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        p = self._peer() or {}
        return {
            "atom_role": "node", "name": p.get("name"), "url": p.get("url"), "version": p.get("version") or None,
            "latency_ms": p.get("latency_ms"), "skew_ms": p.get("skew_ms"), "behind_ops": p.get("behind_ops"),
            "dns_ok": p.get("dns_ok"), "last_ok": p.get("last_ok"), "error": p.get("last_error"),
        }

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.coordinator.async_add_listener(self.async_write_ha_state))


class AtomUpstreamConnectivity(BinarySensorEntity):
    """Un serveur amont répond-il ?"""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator: AtomCoordinator, up_id: str) -> None:
        self.coordinator = coordinator
        self._up_id = up_id
        up = self._up() or {"name": up_id}
        self._attr_unique_id = f"{coordinator.uid}_upstream_{up_id}_connectivity"
        self.entity_id = f"binary_sensor.atom_upstream_{slugify(up['name'])}_connectivity"
        self._attr_name = up["name"]

    def _up(self) -> dict[str, Any] | None:
        return next((u for u in self.coordinator.data["upstreams"] if u["id"] == self._up_id), None)

    @property
    def device_info(self) -> DeviceInfo:
        return self.coordinator.main_device()

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and self._up() is not None

    @property
    def is_on(self) -> bool:
        up = self._up()
        st = self.coordinator.data["upstream_status"].get(self._up_id, {})
        return bool(up and up.get("enabled") and st.get("up"))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        up = self._up() or {}
        st = self.coordinator.data["upstream_status"].get(self._up_id, {})
        return {
            "atom_role": "upstream", "name": up.get("name"), "address": up.get("address"), "enabled": up.get("enabled"),
            "backup": bool(up.get("backup")), "order": up.get("order"), "latency_ms": st.get("latency_ms"),
            "error": st.get("last_error"), "domains": up.get("domains") or [],
        }

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.coordinator.async_add_listener(self.async_write_ha_state))
