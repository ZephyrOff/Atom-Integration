"""Base commune des entités et création des entités dynamiques (nœuds, upstreams, clients)."""
from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import AtomCoordinator


class AtomEntity(CoordinatorEntity[AtomCoordinator]):
    """Entité rattachée à l'appareil principal (le nœud configuré)."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: AtomCoordinator, key: str, entity_id: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.uid}_{key}"
        # Identifiant fixe et prévisible (sensor.atom_queries…) : les cartes et les
        # automatisations le connaissent à l'avance.
        self.entity_id = entity_id

    @property
    def device_info(self) -> DeviceInfo:
        return self.coordinator.main_device()


def setup_dynamic(
    entry: ConfigEntry,
    coordinator: AtomCoordinator,
    add: AddEntitiesCallback,
    builder: Callable[[dict[str, Any]], Iterable[tuple[str, Callable[[], list[Entity]]]]],
) -> None:
    """Ajoute les entités qui apparaissent après le démarrage (nouveau client, nouvel upstream…)."""
    known: set[str] = set()

    @callback
    def _check() -> None:
        new: list[Entity] = []
        for key, make in builder(coordinator.data):
            if key not in known:
                known.add(key)
                new.extend(make())
        if new:
            add(new)

    _check()
    entry.async_on_unload(coordinator.async_add_listener(_check))
