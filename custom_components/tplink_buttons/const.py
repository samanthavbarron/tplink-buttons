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
DEFAULT_ANCHOR_BRIGHTNESS = 50
DEFAULT_STEP_SIZE = 16

BUTTON_UP = "brightness_up"
BUTTON_DOWN = "brightness_down"
BUTTON_TOGGLE = "toggle"
BUTTONS = [BUTTON_UP, BUTTON_DOWN, BUTTON_TOGGLE]

EVENT_TYPE_PRESSED = "pressed"

# Dispatcher signal, formatted with the config entry id.
SIGNAL_PRESS = f"{DOMAIN}_press_{{}}"

# Event fired on the Home Assistant event bus for every detected press.
BUS_EVENT = f"{DOMAIN}_event"

# How long to wait for the device to report the anchor state after we
# write it back, before giving up and re-writing it.
SETTLE_TIMEOUT = 2.0
