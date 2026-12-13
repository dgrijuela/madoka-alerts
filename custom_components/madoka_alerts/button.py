"""Reset the filter timer after the filter has been cleaned."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from pymadoka.features.clean_filter import ResetCleanFilterTimerStatus

from .const import DOMAIN
from .coordinator import MadokaCoordinator
from .entity import MadokaEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: MadokaCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([MadokaResetFilter(coordinator)])


class MadokaResetFilter(MadokaEntity, ButtonEntity):
    """Clears the filter sign and restarts its timer (the same as the thermostat's own reset)."""

    _attr_translation_key = "reset_filter"

    def __init__(self, coordinator: MadokaCoordinator) -> None:
        super().__init__(coordinator, "reset_filter")

    async def async_press(self) -> None:
        async def write(controller):
            await controller.reset_clean_filter_timer.update(ResetCleanFilterTimerStatus())

        await self.coordinator.async_command(write)
