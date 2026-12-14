"""Version d'Atom : signale quand un autre nœud du cluster a une version plus récente."""
from __future__ import annotations

from homeassistant.components.update import UpdateEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import parse_version
from .coordinator import AtomCoordinator
from .entity import AtomEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([AtomVersion(entry.runtime_data)])


class AtomVersion(AtomEntity, UpdateEntity):
    """Version installée sur le nœud configuré ; la « dernière version » est la plus récente du cluster.

    Atom ne se met pas à jour depuis Home Assistant : l'entité informe seulement.
    """

    _attr_name = "Version d'Atom"
    _attr_title = "Atom"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_release_url = "https://github.com/zephyroff/atom-ha"

    def __init__(self, coordinator: AtomCoordinator) -> None:
        super().__init__(coordinator, "version", "update.atom_version")

    @property
    def installed_version(self) -> str:
        return self.coordinator.data["info"].get("version", "")

    @property
    def latest_version(self) -> str:
        versions = [v for v in self.coordinator.versions().values() if v]
        return max(versions, key=parse_version) if versions else self.installed_version
