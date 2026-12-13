# Daikin Madoka Alerts

A Home Assistant integration for the Daikin **BRC1H "Madoka"** wired thermostat over Bluetooth LE. It controls the unit and tells you when it needs attention: air filter, unit errors, warnings, alarms and defrost. It sends the alerts as Home Assistant notifications and to your phone.

> **Status: 0.1.0.** The alert rules are covered by unit tests. The Bluetooth path has not yet been tested on every thermostat and firmware, so please open an issue with your firmware version and a log if something misbehaves.

## What it does

| Feature | Daikin Madoka Alerts | Madoka Assistant (iOS) |
|---|---|---|
| Power, mode (cool, heat, dry, fan, auto) and setpoint | Yes | Yes |
| Indoor and outdoor temperature | Yes | Yes |
| Air filter alert (filter sign) and reset of the filter timer | Yes | Yes |
| Unit error, warning and alarm with the current code (e.g. `U4-01`) | Yes | Alarm notification (refrigerant leak) |
| Last recorded error code (kept after the fault clears) | Yes | Not documented |
| Defrost and hot-start status | Yes | Not documented |
| Notification when the thermostat stops answering | Yes | No |
| Phone notification, Home Assistant notification and bus event | Yes | Phone notification |
| Schedules (setback), date and time (advanced users) | Not yet | Yes |
| Dust box (self-cleaning units) | Not yet | Yes |
| Fan speed, eye brightness, ventilation units | Not yet | Not checked |

Sources for the Madoka Assistant column: its [App Store listing](https://apps.apple.com/mz/app/madoka-assistant/id1375504518) and the Daikin documentation for the BRC1H. Items marked "Not documented" may exist in the unit; we only list what the protocol has been seen to report.

### Alerts

- **Air filter needs cleaning.** The unit's filter sign is on. Clean the filter, then press **Reset filter timer**.
- **Unit error / warning / alarm.** The thermostat's own flag. The message includes the code when the thermostat shows one.
- **Thermostat unreachable.** Announced once after a number of failed polls (default 10), and again when it answers.

Each alert is announced when it appears, not on every poll. Conditions that are already active when Home Assistant starts are announced once. When the thermostat does not report a value, the integration keeps the last known value and never reads it as "all clear".

## Requirements

- Home Assistant 2025.3 or newer, with a working Bluetooth adapter (or a Bluetooth proxy).
- A Daikin BRC1H thermostat. **It has no Wi-Fi.** The connection is Bluetooth LE only.
- Linux with BlueZ is the tested setup. The thermostat is paired once from a terminal (below).

### Pairing

The thermostat only accepts one Bluetooth client at a time, and the pairing has to be confirmed on its screen:

1. On the thermostat, go to the Bluetooth menu and forget any other device.
2. On the machine that runs Home Assistant, run `bluetoothctl`.
3. `agent KeyboardDisplay`, then `remove <MAC>`, then `scan on` until the MAC appears, then `scan off`.
4. `pair <MAC>`, confirm, and accept the code on the thermostat soon after (it cancels after a short time).

If you run Home Assistant in a VM, pass the Bluetooth adapter through to the guest and not to the host.

## Installation

### HACS (recommended)

1. In HACS, open the menu, choose **Custom repositories**, and add `https://github.com/dgrijuela/madoka-alerts` as an **Integration**.
2. Install **Daikin Madoka Alerts** and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration → Daikin Madoka Alerts**.

### Manual

Copy `custom_components/madoka_alerts` into the `custom_components` folder of your Home Assistant configuration, then restart.

## Configuration

When you add the integration you enter:

- **Bluetooth address (MAC)** of the thermostat.
- **Bluetooth adapter**, usually `hci0`.

Options (the cog on the integration):

- **Mobile notification service**, for example `mobile_app_your_phone`. Leave it empty to use only Home Assistant notifications.
- **Seconds between polls** (60 to 900, default 120). Each poll takes several seconds over Bluetooth.
- **Also notify when an alert clears** (off by default).
- **Failed polls before reporting unreachable** (default 10).

## Entities

| Entity | Type | Notes |
|---|---|---|
| Thermostat | Climate | Power, mode, target temperature, current temperature |
| Indoor temperature | Sensor | |
| Outdoor temperature | Sensor | Unknown when the outdoor unit does not report it |
| Last error code | Sensor (diagnostic) | |
| Air filter needs cleaning | Binary sensor (problem) | |
| Unit error / Unit warning / Unit alarm | Binary sensor (problem) | |
| Defrosting | Binary sensor | |
| Reset filter timer | Button | Same command as the thermostat's own reset |

## Automations

Every alert is also fired as an event, `madoka_alerts_alert`, with `address`, `key`, `active`, `title` and `message`:

```yaml
automation:
  - alias: Madoka unit alarm
    trigger:
      - platform: event
        event_type: madoka_alerts_alert
        event_data:
          key: alarm
          active: true
    action:
      - action: notify.mobile_app_your_phone
        data:
          title: "Daikin alarm"
          message: "{{ trigger.event.data.message }}"
```

## Limitations

- **One Bluetooth client at a time.** Remove any other integration that talks to the thermostat before you add this one (for example an older Madoka integration or the official app while it is connected).
- **Commands take several seconds.** The thermostat is polled over Bluetooth, so changes show up after the next refresh.
- **Not covered yet:** fan speed, schedules and setback, date and time, eye brightness, dust box, and ventilation units (VAM).
- **Firmware matters.** The filter reset was reported to be ignored on some firmware until the reset command sent both of its arguments. This integration sends both.

## How the protocol is known

The Bluetooth protocol comes from community work, not from Daikin documentation:

- [`pymadoka-ng`](https://github.com/dasimon135/pymadoka) (MIT), the library this integration uses. It is a fork of [`pymadoka`](https://github.com/mduran80/pymadoka) by Manuel Durán (MIT).
- The unit status bit layout is taken from [`isakLevinson/madoka`](https://github.com/isakLevinson/madoka) (MIT), as documented in `pymadoka-ng`.
- The filter reset arguments come from the discussion in [dasimon135/daikin_madoka#74](https://github.com/dasimon135/daikin_madoka/issues/74) and [#148](https://github.com/dasimon135/daikin_madoka/issues/148).
- The original Home Assistant integration for this thermostat is [mduran80/daikin_madoka](https://github.com/mduran80/daikin_madoka). This project does not copy its code.

If you find a condition the thermostat reports that is not listed here, please open an issue with a Bluetooth capture (`btmon` or an Android/iOS snoop log) and the firmware version.

## Development

```sh
python3 -m unittest discover -s tests -v
```

The alert rules (`custom_components/madoka_alerts/alerts.py`) have no Home Assistant or Bluetooth dependencies and are covered by `tests/test_alerts.py`.

## License

MIT. See [LICENSE](LICENSE).
