"""Capteurs : statistiques, cluster, certificats, nœuds, upstreams."""
from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import slugify

from .coordinator import AtomCoordinator
from .entity import AtomEntity, setup_dynamic

HEAVY_ATTRS = frozenset({"hours", "top_domains", "top_blocked", "top_clients", "per_node", "nodes", "problems"})


def _pairs(rows: list[list[Any]]) -> list[dict[str, Any]]:
    return [{"name": r[0], "count": r[1]} for r in rows]


def _percent(part: float, total: float) -> float:
    return round(part / total * 100, 1) if total else 0.0


def _cert_days(data: dict[str, Any]) -> dict[str, int | None]:
    me = data["health"].get("self", {})
    now = time.time() * 1000
    return {
        k: (int((me[f"{k}_expires"] - now) // 86_400_000) if me.get(f"{k}_expires") else None)
        for k in ("cert", "ca", "web")
    }


def _nodes(data: dict[str, Any]) -> list[dict[str, Any]]:
    me = data["health"].get("self", {})
    rows = [{
        "name": me.get("name"), "self": True, "ok": True, "version": me.get("version"), "latency_ms": None,
        "skew_ms": 0, "behind_ops": 0, "dns_ok": me.get("dns_ok"), "url": None,
    }]
    for p in data["health"].get("peers", []):
        rows.append({
            "name": p["name"], "self": False, "ok": bool(p.get("ok")), "version": p.get("version") or None,
            "latency_ms": p.get("latency_ms") if p.get("ok") else None, "skew_ms": p.get("skew_ms", 0),
            "behind_ops": p.get("behind_ops", 0), "dns_ok": p.get("dns_ok"), "url": p.get("url"),
        })
    return rows


def _paused_until(data: dict[str, Any]) -> datetime | None:
    ms = data["info"].get("paused_until")
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc) if ms else None


def _min_cert(data: dict[str, Any]) -> int | None:
    vals = [v for v in _cert_days(data).values() if v is not None]
    return min(vals) if vals else None


@dataclass(frozen=True, kw_only=True)
class AtomSensorDescription(SensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], Any]
    attrs_fn: Callable[[dict[str, Any]], dict[str, Any]] | None = None


SENSORS: tuple[AtomSensorDescription, ...] = (
    AtomSensorDescription(
        key="queries", name="Requêtes (24 h)", icon="mdi:dns", state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d["stats"]["total"],
    ),
    AtomSensorDescription(
        key="blocked", name="Requêtes bloquées (24 h)", icon="mdi:shield-off", state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d["stats"]["blocked"],
    ),
    AtomSensorDescription(
        key="blocked_percent", name="Part bloquée", icon="mdi:shield-half-full", native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT, value_fn=lambda d: _percent(d["stats"]["blocked"], d["stats"]["total"]),
    ),
    AtomSensorDescription(
        key="latency", name="Latence moyenne", device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MILLISECONDS, state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0, value_fn=lambda d: round(d["stats"]["avg_ms"], 1),
    ),
    AtomSensorDescription(
        key="cache_hit", name="Réponses du cache", icon="mdi:memory", native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT, value_fn=lambda d: _percent(d["stats"]["cached"], d["stats"]["total"]),
    ),
    AtomSensorDescription(
        key="rules", name="Règles chargées", icon="mdi:format-list-checks", state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC, value_fn=lambda d: d["info"].get("rules_loaded", 0),
    ),
    AtomSensorDescription(
        key="hourly", name="Requêtes par heure", icon="mdi:chart-bar",
        # état : requêtes de l'heure en cours ; les attributs servent aux cartes
        value_fn=lambda d: d["stats"]["hours"][-1][0] if d["stats"]["hours"] else 0,
        attrs_fn=lambda d: {
            "hours": d["stats"]["hours"],
            "top_domains": _pairs(d["stats"]["top_domains"]),
            "top_blocked": _pairs(d["stats"]["top_blocked"]),
            "top_clients": _pairs(d["stats"]["top_clients"]),
            "per_node": {d["stats"].get("node_names", {}).get(k, k): v for k, v in d["stats"]["per_node"].items()},
        },
    ),
    AtomSensorDescription(
        key="pause_until", name="Fin de la pause", device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=_paused_until,
    ),
    AtomSensorDescription(
        key="nodes_online", name="Nœuds en ligne", icon="mdi:server-network", state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: sum(1 for n in _nodes(d) if n["ok"]),
        attrs_fn=lambda d: {"total": len(_nodes(d)), "nodes": _nodes(d)},
    ),
    AtomSensorDescription(
        key="problems", name="Alertes de santé", icon="mdi:alert-circle-outline", state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: len(d["health"].get("problems", [])),
        attrs_fn=lambda d: {"problems": d["health"].get("problems", [])},
    ),
    AtomSensorDescription(
        key="cert_days", name="Jours avant expiration du certificat", device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.DAYS, state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC, value_fn=_min_cert,
        attrs_fn=lambda d: {f"{k}_days": v for k, v in _cert_days(d).items()},
    ),
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: AtomCoordinator = entry.runtime_data
    async_add_entities(AtomSensor(coordinator, desc) for desc in SENSORS)

    def nodes(data: dict[str, Any]):
        for p in data["health"].get("peers", []):
            yield f"node:{p['id']}", (lambda p=p: [AtomNodeSensor(coordinator, p["id"], k) for k in NODE_KINDS])

    def upstreams(data: dict[str, Any]):
        for u in data["upstreams"]:
            yield f"up:{u['id']}", (lambda u=u: [AtomUpstreamLatency(coordinator, u["id"])])

    setup_dynamic(entry, coordinator, async_add_entities, nodes)
    setup_dynamic(entry, coordinator, async_add_entities, upstreams)


class AtomSensor(AtomEntity, SensorEntity):
    _unrecorded_attributes = HEAVY_ATTRS

    def __init__(self, coordinator: AtomCoordinator, desc: AtomSensorDescription) -> None:
        super().__init__(coordinator, desc.key, f"sensor.atom_{desc.key}")
        self.entity_description = desc

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        fn = self.entity_description.attrs_fn
        return fn(self.coordinator.data) if fn else None


# ---- un jeu de capteurs par nœud du cluster --------------------------------

NODE_KINDS = {
    "latency": ("Latence", SensorDeviceClass.DURATION, UnitOfTime.MILLISECONDS, "latency_ms"),
    "skew": ("Écart d'horloge", SensorDeviceClass.DURATION, UnitOfTime.SECONDS, "skew_ms"),
    "behind": ("Modifications en attente", None, None, "behind_ops"),
}


class AtomNodeSensor(SensorEntity):
    """Diagnostic d'un autre nœud du cluster (vu depuis le nœud configuré)."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: AtomCoordinator, peer_id: str, kind: str) -> None:
        self.coordinator = coordinator
        self._peer_id = peer_id
        self._kind = kind
        name, dev_class, unit, _ = NODE_KINDS[kind]
        peer = self._peer() or {"name": peer_id}
        self._attr_name = name
        self._attr_device_class = dev_class
        self._attr_native_unit_of_measurement = unit
        self._attr_unique_id = f"{coordinator.uid}_node_{peer_id}_{kind}"
        self.entity_id = f"sensor.{slugify(peer['name'])}_{kind}"

    def _peer(self) -> dict[str, Any] | None:
        return next((p for p in self.coordinator.peers() if p["id"] == self._peer_id), None)

    @property
    def device_info(self) -> DeviceInfo:
        return self.coordinator.node_device(self._peer() or {"id": self._peer_id, "name": self._peer_id})

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and self._peer() is not None

    @property
    def native_value(self) -> Any:
        p = self._peer()
        if not p or not p.get("ok"):
            return None
        v = p.get(NODE_KINDS[self._kind][3])
        if self._kind == "skew" and v is not None:
            return round(v / 1000, 1)
        return v

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.coordinator.async_add_listener(self.async_write_ha_state))


class AtomUpstreamLatency(SensorEntity):
    """Latence d'un serveur amont (DNS, DoT, DoH)."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MILLISECONDS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_name = "Latence"

    def __init__(self, coordinator: AtomCoordinator, up_id: str) -> None:
        self.coordinator = coordinator
        self._up_id = up_id
        up = self._up() or {"name": up_id}
        self._attr_unique_id = f"{coordinator.uid}_upstream_{up_id}_latency"
        self.entity_id = f"sensor.atom_upstream_{slugify(up['name'])}_latency"
        self._attr_name = f"{up['name']} : latence"

    def _up(self) -> dict[str, Any] | None:
        return next((u for u in self.coordinator.data["upstreams"] if u["id"] == self._up_id), None)

    @property
    def device_info(self) -> DeviceInfo:
        return self.coordinator.main_device()

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and self._up() is not None

    @property
    def native_value(self) -> Any:
        up, st = self._up(), self.coordinator.data["upstream_status"].get(self._up_id, {})
        return st.get("latency_ms") if up and up.get("enabled") and st.get("up") else None

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.coordinator.async_add_listener(self.async_write_ha_state))
