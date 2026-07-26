"""Polling coordinator that turns TS25 state changes into button events."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from kasa import AuthenticationError, Device, KasaException, Module

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .const import (
    BUS_EVENT,
    BUTTON_DOWN,
    BUTTON_TOGGLE,
    BUTTON_UP,
    CONF_ANCHOR_BRIGHTNESS,
    CONF_MODE,
    CONF_POLL_INTERVAL,
    CONF_STEP_SIZE,
    DEFAULT_ANCHOR_BRIGHTNESS,
    DEFAULT_MODE,
    DEFAULT_POLL_INTERVAL,
    DEFAULT_STEP_SIZE,
    DOMAIN,
    MODE_BUTTONS,
    SETTLE_TIMEOUT,
    SIGNAL_PRESS,
)

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class SwitchSample:
    """A snapshot of the observable switch state."""

    is_on: bool
    brightness: int


class TplinkButtonsCoordinator(DataUpdateCoordinator[SwitchSample]):
    """Polls a TS25 and infers physical button presses from state deltas.

    In "buttons" mode the switch is pinned to an anchor state (on, at a
    configurable brightness). Any deviation from the anchor is a button
    press; after reporting it we write the anchor back so the next press
    is detectable no matter which button it is.

    In "dial" mode the device is never written to; consecutive samples
    are compared and presses at the range limits are undetectable.
    """

    config_entry: ConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, device: Device
    ) -> None:
        opts = entry.options
        self.device = device
        self.mode: str = opts.get(CONF_MODE, DEFAULT_MODE)
        self.anchor_brightness = int(
            opts.get(CONF_ANCHOR_BRIGHTNESS, DEFAULT_ANCHOR_BRIGHTNESS)
        )
        self.step_size = int(opts.get(CONF_STEP_SIZE, DEFAULT_STEP_SIZE))
        self._settle_deadline: float | None = None
        self._ha_device_id: str | None = None
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {device.host}",
            update_interval=timedelta(
                seconds=float(opts.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL))
            ),
        )

    @property
    def anchor(self) -> SwitchSample:
        """The neutral state the switch is pinned to in buttons mode."""
        return SwitchSample(True, self.anchor_brightness)

    async def _async_update_data(self) -> SwitchSample:
        try:
            await self.device.update()
        except AuthenticationError as ex:
            raise ConfigEntryAuthFailed from ex
        except (KasaException, TimeoutError) as ex:
            raise UpdateFailed(f"Error polling {self.device.host}: {ex}") from ex

        light = self.device.modules[Module.Light]
        sample = SwitchSample(bool(self.device.is_on), int(light.brightness))

        if self.mode != MODE_BUTTONS:
            if self.data is not None:
                self._fire(self._detect(self.data, sample))
            return sample

        now = time.monotonic()

        if self.data is None:
            # Startup: pin the switch to the anchor without firing events.
            if sample != self.anchor:
                await self._write_anchor()
                self._settle_deadline = now + SETTLE_TIMEOUT
            return sample

        if self._settle_deadline is not None:
            # We recently wrote the anchor; wait for the device to report it
            # so our own write is never mistaken for a press.
            if sample == self.anchor:
                self._settle_deadline = None
            elif now >= self._settle_deadline:
                _LOGGER.debug(
                    "%s did not settle to anchor, re-writing", self.device.host
                )
                await self._write_anchor()
                self._settle_deadline = now + SETTLE_TIMEOUT
            return sample

        events = self._detect(self.anchor, sample)
        if events:
            self._fire(events)
            await self._write_anchor()
            self._settle_deadline = now + SETTLE_TIMEOUT
        return sample

    def _detect(
        self, base: SwitchSample, cur: SwitchSample
    ) -> list[dict[str, Any]]:
        """Translate a state delta into one or more button press events."""
        events: list[dict[str, Any]] = []
        if cur.brightness != base.brightness:
            delta = cur.brightness - base.brightness
            events.append(
                {
                    "button": BUTTON_UP if delta > 0 else BUTTON_DOWN,
                    "count": max(1, round(abs(delta) / self.step_size)),
                    "delta": delta,
                }
            )
        if cur.is_on != base.is_on:
            events.append(
                {
                    "button": BUTTON_TOGGLE,
                    "count": 1,
                    "to_state": "on" if cur.is_on else "off",
                }
            )
        return events

    @callback
    def simulate_press(self, button: str) -> None:
        """Fire a press event as if the physical button had been pressed."""
        self._fire([{"button": button, "count": 1, "virtual": True}])

    def _fire(self, events: list[dict[str, Any]]) -> None:
        if not events:
            return
        if self._ha_device_id is None:
            device_entry = dr.async_get(self.hass).async_get_device(
                identifiers={(DOMAIN, self.device.device_id)}
            )
            self._ha_device_id = device_entry.id if device_entry else None
        for event in events:
            _LOGGER.debug("%s press: %s", self.device.host, event)
            async_dispatcher_send(
                self.hass, SIGNAL_PRESS.format(self.config_entry.entry_id), event
            )
            self.hass.bus.async_fire(
                BUS_EVENT,
                {
                    **event,
                    "device_id": self._ha_device_id,
                    "name": self.device.alias,
                },
            )

    async def _write_anchor(self) -> None:
        try:
            light = self.device.modules[Module.Light]
            if int(light.brightness) != self.anchor_brightness:
                await light.set_brightness(self.anchor_brightness)
            if not self.device.is_on:
                await self.device.turn_on()
        except (KasaException, TimeoutError) as ex:
            _LOGGER.warning(
                "Failed to reset %s to anchor state: %s", self.device.host, ex
            )
