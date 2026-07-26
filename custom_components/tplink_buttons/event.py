"""Event entities for button presses."""

from __future__ import annotations

from typing import Any

from homeassistant.components.event import EventDeviceClass, EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import TplinkButtonsConfigEntry
from .const import BUTTONS, EVENT_TYPE_PRESSED, SIGNAL_PRESS
from .coordinator import TplinkButtonsCoordinator
from .entity import build_device_info

_EVENT_DATA_KEYS = ("count", "delta", "to_state", "virtual")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TplinkButtonsConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    entities: list[EventEntity] = [
        TplinkButtonEvent(coordinator, entry.entry_id, button)
        for button in BUTTONS
    ]
    entities.append(TplinkCombinedEvent(coordinator, entry.entry_id))
    async_add_entities(entities)


class TplinkBaseEvent(EventEntity):
    """Base for press event entities fed by the coordinator dispatcher."""

    _attr_has_entity_name = True
    _attr_device_class = EventDeviceClass.BUTTON
    _attr_should_poll = False

    def __init__(
        self, coordinator: TplinkButtonsCoordinator, entry_id: str
    ) -> None:
        self._entry_id = entry_id
        self._attr_device_info = build_device_info(coordinator)
        self._device_id = coordinator.device.device_id

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, SIGNAL_PRESS.format(self._entry_id), self._handle_press
            )
        )

    @callback
    def _handle_press(self, event: dict[str, Any]) -> None:
        raise NotImplementedError


class TplinkButtonEvent(TplinkBaseEvent):
    """One event entity per physical button (Hue remote style)."""

    _attr_event_types = [EVENT_TYPE_PRESSED]

    def __init__(
        self,
        coordinator: TplinkButtonsCoordinator,
        entry_id: str,
        button: str,
    ) -> None:
        super().__init__(coordinator, entry_id)
        self._button = button
        self._attr_translation_key = button
        self._attr_unique_id = f"{self._device_id}_{button}"

    @callback
    def _handle_press(self, event: dict[str, Any]) -> None:
        if event.get("button") != self._button:
            return
        self._trigger_event(
            EVENT_TYPE_PRESSED,
            {k: event[k] for k in _EVENT_DATA_KEYS if k in event},
        )
        self.async_write_ha_state()


class TplinkCombinedEvent(TplinkBaseEvent):
    """A single event entity per switch; event_type identifies the button."""

    _attr_event_types = BUTTONS
    _attr_translation_key = "button"

    def __init__(
        self, coordinator: TplinkButtonsCoordinator, entry_id: str
    ) -> None:
        super().__init__(coordinator, entry_id)
        self._attr_unique_id = f"{self._device_id}_button"

    @callback
    def _handle_press(self, event: dict[str, Any]) -> None:
        self._trigger_event(
            event["button"],
            {k: event[k] for k in _EVENT_DATA_KEYS if k in event},
        )
        self.async_write_ha_state()
