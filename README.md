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

## Entities

Per switch:

| Entity | Description |
| --- | --- |
| `event.<name>_brightness_up` | Fires `pressed` on each up press (`count` in event data if several presses landed in one poll window) |
| `event.<name>_brightness_down` | Same, for down |
| `event.<name>_toggle` | Fires `pressed` on toggle (`to_state`: on/off) |
| `event.<name>_button` | Combined entity; `event_type` is `brightness_up` / `brightness_down` / `toggle` |
| `sensor.<name>_brightness_level` | Stored brightness % (meaningful in dial mode) |
| `binary_sensor.<name>_power_state` | On/off state (meaningful in dial mode) |
| `button.<name>_press_*` | Virtual buttons: pressing them in HA fires the same events as a physical press (with `virtual: true` in the event data) |

Every press also fires a `tplink_buttons_event` on the Home Assistant event
bus with `device_id`, `name`, `button`, `count`, and `delta`/`to_state`.

## Installation

### HACS (custom repository)

1. HACS → Integrations → ⋮ → Custom repositories
2. Add this repository URL, category **Integration**
3. Install "TP-Link Switch Buttons" and restart Home Assistant

### Manual

Copy `custom_components/tplink_buttons` into your `config/custom_components/`
directory and restart Home Assistant.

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

| Option | Default | Meaning |
| --- | --- | --- |
| Poll interval | 0.5 s | Press-to-event latency ceiling |
| Detection mode | buttons | See above |
| Anchor brightness | 50 | Neutral brightness in buttons mode |
| Brightness % per press | 16 | Used to infer press `count` from a brightness delta |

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
