"""Alert conditions the unit reports: filter, error, warning, alarm, defrost."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import MadokaCoordinator
from .entity import MadokaEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: MadokaCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            MadokaCondition(coordinator, "filter", "air_filter", BinarySensorDeviceClass.PROBLEM),
            MadokaCondition(coordinator, "error", "unit_error", BinarySensorDeviceClass.PROBLEM),
            MadokaCondition(coordinator, "warning", "unit_warning", BinarySensorDeviceClass.PROBLEM),
            MadokaCondition(coordinator, "alarm", "unit_alarm", BinarySensorDeviceClass.PROBLEM),
            MadokaCondition(coordinator, "defrost", "defrost", None),
        ]
    )


class MadokaCondition(MadokaEntity, BinarySensorEntity):
    """One flag from the unit. Unknown (not reported) shows as unknown, never off."""

    def __init__(
        self,
        coordinator: MadokaCoordinator,
        key: str,
        translation_key: str,
        device_class: BinarySensorDeviceClass | None,
    ) -> None:
        super().__init__(coordinator, key)
        self._key = key
        self._attr_translation_key = translation_key
        self._attr_device_class = device_class

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.get(self._key)
