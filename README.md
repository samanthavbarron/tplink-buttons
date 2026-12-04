<!-- moved-to-tangled -->
> [!IMPORTANT]
> **This repository has moved to [tangled.org/samantha.wiki/tplink-buttons](https://tangled.org/samantha.wiki/tplink-buttons).**
> This GitHub copy is archived and no longer updated.

# TP-Link Switch Buttons

Use TP-Link Wi-Fi dimmer switches (TS25 and similar) as **generic button pads**
in Home Assistant.

A TS25 that isn't wired to a load is still a nice 3-button wall control:
brightness-up, brightness-down, and a toggle. The stock integrations only
expose it as a `light`. This integration watches the switch's state and turns
physical presses into Home Assistant **event entities** you can use in any
automation, for any purpose.

## How it works

TP-Link's local protocol has no push notifications and no "button pressed"
message — presses are only observable as state changes (the toggle flips the
on/off state; up/down change the stored brightness). This integration polls
the switch directly over the LAN (default: every 0.5 s, configurable) and
infers presses from the deltas.

Two detection modes (per switch, in the integration options):

- **buttons** (default): after every detected press the switch is written back
  to a neutral "anchor" state (on, 50% brightness). This makes *every* press
  detectable — including brightness-up at max brightness, or repeated toggles.
  The switch's own LED level indicator will rest at the anchor level.
- **dial**: the switch is never written to. The brightness sensor then acts as
  a persistent multi-position dial and the power sensor as a real toggle, but
  presses that don't change state (up at max, down at min) are invisible.

## Triggers and entities

Automations trigger on presses via **device triggers**: pick the switch's
device in the automation editor and choose "Brightness up pressed",
"Brightness down pressed", or "Toggle pressed". Under the hood every press
fires a `tplink_buttons_event` on the Home Assistant event bus with
`device_id`, `name`, `button`, `count` (several presses can land in one poll
window), and `delta`/`to_state` — usable directly as an event trigger too.

Per switch:

| Entity | Description |
| --- | --- |
| `button.<name>_press_*` | Virtual buttons: pressing them in HA fires the same press events as the physical button (with `virtual: true` in the event data) |
| `sensor.<name>_brightness_level` | Stored brightness % — dial mode only |
| `binary_sensor.<name>_power_state` | On/off state — dial mode only |

## Installation

### HACS

HACS only installs from GitHub, so use the read-only GitHub mirror:

1. HACS → ⋮ → Custom repositories
2. Repository: `samanthavbarron/tplink-buttons`, type: **Integration**
3. Install "TP-Link Switch Buttons" and restart Home Assistant

### Manual

Download `tplink_buttons.zip` from the latest release, extract it into your
`config/custom_components/` directory (so the files sit in
`config/custom_components/tplink_buttons/`), and restart Home Assistant.

Or from a checkout:

```sh
cp -r custom_components/tplink_buttons /path/to/config/custom_components/
```

## Development

Development happens on GitLab (source of truth);
[github.com/samanthavbarron/tplink-buttons](https://github.com/samanthavbarron/tplink-buttons)
is an automated read-only mirror that exists so HACS can install the
integration. Issues and merge requests belong on GitLab.

## Configuration

Settings → Devices & Services → Add Integration → **TP-Link Switch Buttons**.

Two ways to add a switch:

- **Reuse a device from the TP-Link Smart Home integration** (recommended):
  picks up the host and credentials the core `tplink` integration already
  stores — no credentials to type. You can keep or disable the core entry
  afterwards; keeping it just means the device is polled by both.
- **Manual**: host/IP plus your TP-Link cloud credentials (the ones the
  device was provisioned with; needed for the KLAP handshake — traffic stays
  local).

On first setup the integration **disables the core tplink `light`, `number`
(smooth transitions), and `select` (preset) entities** for that switch, so
the device stops being grouped with real lights in area cards, voice
assistants, and light automations. This happens once — if you re-enable any
of them in the entity registry they stay enabled.

### Options

To change a switch's IP address, open its integration entry's **Reconfigure**
action and enter the new address. The integration uses the saved credentials
and verifies the switch's existing device identity before saving the change.
Existing button entities, options and automations are retained. Update the core
TP-Link integration separately if it is also configured for that switch.

| Option | Default | Meaning |
| --- | --- | --- |
| Poll interval | 0.5 s | Press-to-event latency ceiling |
| Detection mode | buttons | See above |
| Anchor brightness | 51 | Neutral brightness in buttons mode |
| Brightness % per press | 16 | Used to infer press `count` from a brightness delta |

On the TS25, physical up/down presses snap the brightness to a 7-level grid
(measured: 1 / 18 / 34 / 51 / 67 / 84 / 100). The default anchor of 51 sits
on that grid so that every press moves brightness by a full step (±16–17)
and multi-press counts are inferred correctly. If you change the anchor,
pick a grid value.

## Caveats

- Latency is bounded by the poll interval — a press fires its event within
  one poll, typically well under a second at the default interval.
- Presses that land while a previous press is being reset to the anchor
  (a window of roughly one poll interval) can be missed.
- On dimmers that turn off when dimmed to minimum, a long dim-down may emit
  a `toggle` event alongside `brightness_down`.
- Designed for switches that are **not wired to a real load**. Buttons mode
  writes to the switch after every press; if the switch actually controls
  your hallway light, you'll have a flickery hallway.

## Development status

Tested against TS25 (fw 1.2.1) on Home Assistant 2026.3 with python-kasa
0.10.x. Other python-kasa-supported dimmers (HS220/KS220/ES20M, etc.) should
work via manual setup but are unverified.
