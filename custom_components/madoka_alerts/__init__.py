"""Daikin Madoka Alerts: control and alerts for the BRC1H thermostat over Bluetooth LE."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from pymadoka import Controller

from .const import (
    CONF_ADAPTER,
    CONF_ADDRESS,
    CONF_NOTIFY_ON_RESOLVED,
    CONF_NOTIFY_SERVICE,
    CONF_SCAN_INTERVAL,
    CONF_UNREACHABLE_AFTER,
    DEFAULT_ADAPTER,
    DEFAULT_NOTIFY_ON_RESOLVED,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_UNREACHABLE_AFTER,
    DOMAIN,
)
from .coordinator import MadokaCoordinator

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.CLIMATE,
    Platform.SENSOR,
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up one thermostat."""
    address = entry.data[CONF_ADDRESS]
    options = entry.options

    controller = Controller(
        address,
        adapter=entry.data.get(CONF_ADAPTER, DEFAULT_ADAPTER),
        hass=hass,
        name=f"Daikin Madoka {address}",
    )
    coordinator = MadokaCoordinator(
        hass,
        controller,
        address,
        scan_interval=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        notify_service=options.get(CONF_NOTIFY_SERVICE),
        notify_on_resolved=options.get(CONF_NOTIFY_ON_RESOLVED, DEFAULT_NOTIFY_ON_RESOLVED),
        unreachable_after=options.get(CONF_UNREACHABLE_AFTER, DEFAULT_UNREACHABLE_AFTER),
    )
    # Raises ConfigEntryNotReady when the thermostat does not answer yet, so
    # Home Assistant retries in the background.
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    entry.async_on_unload(coordinator.async_shutdown)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload one thermostat."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unloaded


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload so new options (interval, notification target) take effect."""
    await hass.config_entries.async_reload(entry.entry_id)
