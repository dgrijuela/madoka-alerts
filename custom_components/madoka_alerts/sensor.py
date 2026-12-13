"""Temperatures and the last error code."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfTemperature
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
            MadokaTemperature(coordinator, "indoor", "indoor_temperature"),
            MadokaTemperature(coordinator, "outdoor", "outdoor_temperature"),
            MadokaLastErrorCode(coordinator),
        ]
    )


class MadokaTemperature(MadokaEntity, SensorEntity):
    """Indoor or outdoor temperature as the thermostat reports it (whole degrees)."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: MadokaCoordinator, key: str, translation_key: str) -> None:
        super().__init__(coordinator, key)
        self._key = key
        self._attr_translation_key = translation_key

    @property
    def native_value(self) -> float | None:
        return self.coordinator.data.get(self._key)


class MadokaLastErrorCode(MadokaEntity, SensorEntity):
    """The last code the unit recorded, even after it cleared (for example U4-01)."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "last_error_code"

    def __init__(self, coordinator: MadokaCoordinator) -> None:
        super().__init__(coordinator, "last_error_code")

    @property
    def native_value(self) -> str | None:
        return self.coordinator.data.get("last_error_code")
