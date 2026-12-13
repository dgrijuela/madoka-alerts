"""Alert logic for the Daikin Madoka thermostat.

Decides which unit conditions are active and when the user should hear about
them. It has no Home Assistant or Bluetooth imports, so it is tested on its own
(see tests/test_alerts.py).

Rules:
- A condition is announced on its rising edge (not reported -> reported), not on
  every poll.
- A value the thermostat did not report (None) is never read as "all clear" and
  never raises an alert. The last known value is kept instead.
- At startup nothing is known yet, so conditions that are already active are
  announced once.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional

FILTER = "filter"
ERROR = "error"
WARNING = "warning"
ALARM = "alarm"
UNREACHABLE = "unreachable"

#: Conditions the unit reports itself.
UNIT_ALERT_KEYS = (FILTER, ERROR, WARNING, ALARM)

_TITLES = {
    FILTER: "Air filter",
    ERROR: "Unit error",
    WARNING: "Unit warning",
    ALARM: "Unit alarm",
    UNREACHABLE: "Thermostat unreachable",
}


@dataclass(frozen=True)
class AlertEvent:
    """A change the user should hear about."""

    key: str
    active: bool
    title: str
    message: str


def describe(key: str, error_code: Optional[str] = None) -> str:
    """Human-readable text for a condition that just became active."""
    if key == FILTER:
        return "The air filter needs cleaning. Reset the filter timer after cleaning it."
    if key == ERROR:
        return _with_code("The unit reports an error", error_code)
    if key == WARNING:
        return _with_code("The unit reports a warning", error_code)
    if key == ALARM:
        return _with_code("The unit raised an alarm", error_code)
    if key == UNREACHABLE:
        return "The thermostat cannot be reached over Bluetooth."
    raise KeyError(key)


def _with_code(text: str, error_code: Optional[str]) -> str:
    return f"{text} {error_code}." if error_code else f"{text}."


def merge_known(previous: Mapping[str, Optional[bool]], current: Mapping[str, Optional[bool]]) -> dict:
    """Keep the last known value for every condition the unit did not report."""
    merged = dict(previous)
    for key, value in current.items():
        if value is not None:
            merged[key] = value
    return merged


def compute_events(
    previous: Mapping[str, Optional[bool]],
    current: Mapping[str, Optional[bool]],
    error_code: Optional[str] = None,
    notify_on_resolved: bool = False,
) -> list[AlertEvent]:
    """Events for the conditions that changed since the last poll.

    ``previous`` is the last known state (see ``merge_known``). Pass an empty
    mapping at startup.
    """
    events: list[AlertEvent] = []
    for key in UNIT_ALERT_KEYS:
        now = current.get(key)
        if now is None:
            continue
        before = bool(previous.get(key))
        if now and not before:
            events.append(AlertEvent(key, True, _TITLES[key], describe(key, error_code)))
        elif before and not now and notify_on_resolved:
            events.append(AlertEvent(key, False, _TITLES[key], f"{_TITLES[key]} cleared."))
    return events


def unreachable_event(failures: int, threshold: int, already_alerted: bool) -> Optional[AlertEvent]:
    """Announce that the thermostat stopped answering, once per outage."""
    if failures >= threshold and not already_alerted:
        return AlertEvent(UNREACHABLE, True, _TITLES[UNREACHABLE], describe(UNREACHABLE))
    return None


def recovered_event(already_alerted: bool) -> Optional[AlertEvent]:
    """Announce that the thermostat answers again after an outage that was announced."""
    if already_alerted:
        return AlertEvent(UNREACHABLE, False, _TITLES[UNREACHABLE], "The thermostat is reachable again.")
    return None
