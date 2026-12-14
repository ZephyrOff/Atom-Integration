"""Boutons : pause du filtrage, reprise, vider le cache, synchroniser les listes."""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import AtomApi, AtomError
from .coordinator import AtomCoordinator
from .entity import AtomEntity


@dataclass(frozen=True, kw_only=True)
class AtomButtonDescription(ButtonEntityDescription):
    press_fn: Callable[[AtomApi], Awaitable[object]]


BUTTONS: tuple[AtomButtonDescription, ...] = (
    AtomButtonDescription(key="pause_5", name="Pause 5 min", icon="mdi:timer-pause-outline", press_fn=lambda a: a.pause(5)),
    AtomButtonDescription(key="pause_30", name="Pause 30 min", icon="mdi:timer-pause-outline", press_fn=lambda a: a.pause(30)),
    AtomButtonDescription(key="pause_60", name="Pause 60 min", icon="mdi:timer-pause-outline", press_fn=lambda a: a.pause(60)),
    AtomButtonDescription(key="resume", name="Reprendre le filtrage", icon="mdi:play-circle-outline", press_fn=lambda a: a.pause(0)),
    AtomButtonDescription(key="flush_cache", name="Vider le cache", icon="mdi:delete-sweep-outline", press_fn=lambda a: a.flush_cache()),
    AtomButtonDescription(key="refresh_lists", name="Synchroniser les listes", icon="mdi:cloud-sync-outline", press_fn=lambda a: a.refresh_lists()),
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: AtomCoordinator = entry.runtime_data
    async_add_entities(AtomButton(coordinator, d) for d in BUTTONS)


class AtomButton(AtomEntity, ButtonEntity):
    def __init__(self, coordinator: AtomCoordinator, desc: AtomButtonDescription) -> None:
        super().__init__(coordinator, f"button_{desc.key}", f"button.atom_{desc.key}")
        self.entity_description = desc

    async def async_press(self) -> None:
        try:
            await self.entity_description.press_fn(self.coordinator.api)
        except AtomError as err:
            raise HomeAssistantError(f"Atom : {err}") from err
        await self.coordinator.refresh_after_action()
