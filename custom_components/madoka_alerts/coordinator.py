"""Polls the thermostat and turns unit conditions into alerts."""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import Any, Awaitable, Callable

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from pymadoka import Controller

from . import alerts
from .const import DOMAIN, EVENT_ALERT

_LOGGER = logging.getLogger(__name__)


def collect_status(controller: Controller) -> dict[str, Any]:
    """Flatten the features' last statuses into one dict.

    A feature that has never answered has no status yet; its values are None,
    which the alert rules read as "not reported".
    """

    def value(feature: str, attribute: str) -> Any:
        feat = getattr(controller, feature, None)
        status = getattr(feat, "status", None) if feat is not None else None
        return getattr(status, attribute, None) if status is not None else None

    return {
        "power": value("power_state", "turn_on"),
        "mode": value("operation_mode", "operation_mode"),
        "cooling": value("set_point", "cooling_set_point"),
        "heating": value("set_point", "heating_set_point"),
        "indoor": value("temperatures", "indoor"),
        "outdoor": value("temperatures", "outdoor"),
        "filter": value("clean_filter_indicator", "clean_filter_indicator"),
        "error": value("unit_status", "error"),
        "warning": value("unit_status", "warning"),
        "alarm": value("unit_status", "alarm"),
        "defrost": value("unit_status", "defrost"),
        "error_code": value("unit_status", "error_code"),
        "last_error_code": value("unit_status", "last_error_code"),
    }


class MadokaCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """One poll loop per thermostat.

    The thermostat accepts one Bluetooth connection at a time, so polls and
    commands share a lock. Each command is followed by a refresh.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        controller: Controller,
        address: str,
        scan_interval: int,
        notify_service: str | None,
        notify_on_resolved: bool,
        unreachable_after: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} {address}",
            update_interval=timedelta(seconds=scan_interval),
        )
        self.controller = controller
        self.address = address
        self.notify_service = notify_service or None
        self.notify_on_resolved = notify_on_resolved
        self.unreachable_after = unreachable_after
        self.lock = asyncio.Lock()
        self._known: dict[str, bool | None] = {}
        self._failures = 0
        self._unreachable_announced = False

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            async with self.lock:
                await self.controller.update(query_retries=1)
        except Exception as err:  # noqa: BLE001 - every BLE failure means "no answer"
            self._failures += 1
            _LOGGER.debug("Poll %s failed (%d in a row): %s", self.address, self._failures, err)
            if (event := alerts.unreachable_event(
                self._failures, self.unreachable_after, self._unreachable_announced
            )):
                self._unreachable_announced = True
                await self._announce(event)
            raise UpdateFailed(f"Thermostat did not answer: {err}") from err

        self._failures = 0
        if (event := alerts.recovered_event(self._unreachable_announced)):
            self._unreachable_announced = False
            await self._announce(event)

        data = collect_status(self.controller)
        await self._check_unit_alerts(data)
        return data

    async def _check_unit_alerts(self, data: dict[str, Any]) -> None:
        current = {key: data.get(key) for key in alerts.UNIT_ALERT_KEYS}
        events = alerts.compute_events(
            self._known, current, data.get("error_code"), self.notify_on_resolved
        )
        self._known = alerts.merge_known(self._known, current)
        for event in events:
            await self._announce(event)

    async def async_command(self, action: Callable[[Controller], Awaitable[Any]]) -> None:
        """Run one write on the thermostat, then refresh the entities."""
        try:
            async with self.lock:
                await action(self.controller)
        except Exception as err:  # noqa: BLE001
            raise HomeAssistantError(f"The thermostat did not accept the command: {err}") from err
        await self.async_request_refresh()

    async def async_shutdown(self) -> None:
        """Release the Bluetooth connection when the entry is unloaded."""
        await super().async_shutdown()
        await self.controller.stop()

    async def _announce(self, event: alerts.AlertEvent) -> None:
        title = f"Daikin Madoka: {event.title}"
        notification_id = f"{DOMAIN}_{self.address}_{event.key}"
        if event.active:
            persistent_notification.async_create(
                self.hass, event.message, title=title, notification_id=notification_id
            )
        else:
            persistent_notification.async_dismiss(self.hass, notification_id)

        if self.notify_service and (event.active or self.notify_on_resolved):
            await self.hass.services.async_call(
                "notify",
                self.notify_service,
                {"title": title, "message": event.message},
                blocking=False,
            )

        self.hass.bus.async_fire(
            EVENT_ALERT,
            {
                "address": self.address,
                "key": event.key,
                "active": event.active,
                "title": event.title,
                "message": event.message,
            },
        )
