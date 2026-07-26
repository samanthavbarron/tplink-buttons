"""Constants for the TP-Link Switch Buttons integration."""

from __future__ import annotations

DOMAIN = "tplink_buttons"

CONF_DEVICE_CONFIG = "device_config"
CONF_POLL_INTERVAL = "poll_interval"
CONF_MODE = "mode"
CONF_ANCHOR_BRIGHTNESS = "anchor_brightness"
CONF_STEP_SIZE = "step_size"

MODE_BUTTONS = "buttons"
MODE_DIAL = "dial"

DEFAULT_POLL_INTERVAL = 0.5
DEFAULT_MODE = MODE_BUTTONS
# Physical presses snap to a 7-level grid (~1/18/34/51/67/84/100 on the
# TS25); the anchor must sit on the grid or press-count inference from
# brightness deltas is off by one step.
DEFAULT_ANCHOR_BRIGHTNESS = 51
DEFAULT_STEP_SIZE = 16

BUTTON_UP = "brightness_up"
BUTTON_DOWN = "brightness_down"
BUTTON_TOGGLE = "toggle"
BUTTONS = [BUTTON_UP, BUTTON_DOWN, BUTTON_TOGGLE]

# Event fired on the Home Assistant event bus for every detected press.
BUS_EVENT = f"{DOMAIN}_event"

# How long to wait for the device to report the anchor state after we
# write it back, before giving up and re-writing it.
SETTLE_TIMEOUT = 2.0
