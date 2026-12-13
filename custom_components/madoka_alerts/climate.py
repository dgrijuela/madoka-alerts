"""The thermostat as a climate entity."""

from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ATTR_TEMPERATURE,
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from pymadoka.features.operationmode import OperationModeEnum, OperationModeStatus
from pymadoka.features.power import PowerStateStatus

from .const import DOMAIN, MAX_SETPOINT, MIN_SETPOINT
from .coordinator import MadokaCoordinator
from .entity import MadokaEntity

MODE_TO_DAIKIN = {
    HVACMode.COOL: OperationModeEnum.COOL,
    HVACMode.HEAT: OperationModeEnum.HEAT,
    HVACMode.DRY: OperationModeEnum.DRY,
    HVACMode.FAN_ONLY: OperationModeEnum.FAN,
    HVACMode.AUTO: OperationModeEnum.AUTO,
}
DAIKIN_TO_MODE = {value: key for key, value in MODE_TO_DAIKIN.items()}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: MadokaCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([MadokaClimate(coordinator)])


class MadokaClimate(MadokaEntity, ClimateEntity):
    """Power, mode and setpoint of the thermostat.

    In AUTO the setpoint shown is the cooling one. Range mode (separate heating
    and cooling setpoints) is left as the thermostat has it.
    """

    _attr_name = None
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_target_temperature_step = 1
    _attr_min_temp = MIN_SETPOINT
    _attr_max_temp = MAX_SETPOINT
    _attr_hvac_modes = [HVACMode.OFF, *MODE_TO_DAIKIN]
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )

    def __init__(self, coordinator: MadokaCoordinator) -> None:
        super().__init__(coordinator, "climate")

    @property
    def current_temperature(self) -> float | None:
        return self.coordinator.data.get("indoor")

    @property
    def hvac_mode(self) -> HVACMode | None:
        data = self.coordinator.data
        if data.get("power") is False:
            return HVACMode.OFF
        mode = data.get("mode")
        if mode is None:
            return None
        return DAIKIN_TO_MODE.get(mode, HVACMode.AUTO)

    @property
    def target_temperature(self) -> float | None:
        data = self.coordinator.data
        if self.hvac_mode == HVACMode.HEAT:
            return data.get("heating")
        return data.get("cooling")

    async def async_set_temperature(self, **kwargs: Any) -> None:
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is None:
            return
        target = round(temperature)
        heating = self.hvac_mode == HVACMode.HEAT

        async def write(controller):
            # Reuse the parsed status: it echoes the thermostat's own limits
            # back, so only the setpoint changes.
            if controller.set_point.status is None:
                await controller.set_point.query()
            status = controller.set_point.status
            if heating:
                status.heating_set_point = target
            else:
                status.cooling_set_point = target
            await controller.set_point.update(status)

        await self.coordinator.async_command(write)

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        if hvac_mode == HVACMode.OFF:
            await self.async_turn_off()
            return
        daikin_mode = MODE_TO_DAIKIN.get(hvac_mode)
        if daikin_mode is None:
            raise HomeAssistantError(f"Mode {hvac_mode} is not supported by this thermostat")

        async def write(controller):
            await controller.operation_mode.update(OperationModeStatus(daikin_mode))
            await controller.power_state.update(PowerStateStatus(True))

        await self.coordinator.async_command(write)

    async def async_turn_on(self) -> None:
        async def write(controller):
            await controller.power_state.update(PowerStateStatus(True))

        await self.coordinator.async_command(write)

    async def async_turn_off(self) -> None:
        async def write(controller):
            await controller.power_state.update(PowerStateStatus(False))

        await self.coordinator.async_command(write)
