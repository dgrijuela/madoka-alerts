"""Setup and options for the thermostat."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv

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
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)

MAC_RE = re.compile(r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$")


class MadokaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a thermostat by its Bluetooth address."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            address = user_input[CONF_ADDRESS].strip().upper()
            if not MAC_RE.match(address):
                errors[CONF_ADDRESS] = "invalid_address"
            else:
                await self.async_set_unique_id(address)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"Daikin Madoka {address}",
                    data={CONF_ADDRESS: address, CONF_ADAPTER: user_input[CONF_ADAPTER].strip()},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADDRESS): str,
                    vol.Required(CONF_ADAPTER, default=DEFAULT_ADAPTER): str,
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> MadokaOptionsFlow:
        return MadokaOptionsFlow()


class MadokaOptionsFlow(OptionsFlow):
    """Notification target, polling interval and when to stay quiet."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            service = (user_input.get(CONF_NOTIFY_SERVICE) or "").strip()
            if service.startswith("notify."):
                service = service[len("notify."):]
            return self.async_create_entry(
                title="",
                data={
                    CONF_NOTIFY_SERVICE: service,
                    CONF_SCAN_INTERVAL: user_input[CONF_SCAN_INTERVAL],
                    CONF_NOTIFY_ON_RESOLVED: user_input[CONF_NOTIFY_ON_RESOLVED],
                    CONF_UNREACHABLE_AFTER: user_input[CONF_UNREACHABLE_AFTER],
                },
            )

        options = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_NOTIFY_SERVICE,
                    description={"suggested_value": options.get(CONF_NOTIFY_SERVICE, "")},
                ): str,
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): vol.All(vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)),
                vol.Required(
                    CONF_NOTIFY_ON_RESOLVED,
                    default=options.get(CONF_NOTIFY_ON_RESOLVED, DEFAULT_NOTIFY_ON_RESOLVED),
                ): cv.boolean,
                vol.Required(
                    CONF_UNREACHABLE_AFTER,
                    default=options.get(CONF_UNREACHABLE_AFTER, DEFAULT_UNREACHABLE_AFTER),
                ): vol.All(vol.Coerce(int), vol.Range(min=2, max=100)),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
