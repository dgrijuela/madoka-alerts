"""Constants for the Daikin Madoka Alerts integration."""

DOMAIN = "madoka_alerts"

CONF_ADDRESS = "address"
CONF_ADAPTER = "adapter"
CONF_NOTIFY_SERVICE = "notify_service"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_NOTIFY_ON_RESOLVED = "notify_on_resolved"
CONF_UNREACHABLE_AFTER = "unreachable_after"

DEFAULT_ADAPTER = "hci0"
DEFAULT_SCAN_INTERVAL = 120  # seconds; each poll takes several seconds over BLE
DEFAULT_NOTIFY_ON_RESOLVED = False
DEFAULT_UNREACHABLE_AFTER = 10  # consecutive failed polls

MIN_SCAN_INTERVAL = 60
MAX_SCAN_INTERVAL = 900

#: Fired on the Home Assistant bus for every alert event, so automations can use it.
EVENT_ALERT = "madoka_alerts_alert"

#: Setpoint limits used by the climate entity (the BRC1H accepts whole degrees).
MIN_SETPOINT = 16
MAX_SETPOINT = 32
