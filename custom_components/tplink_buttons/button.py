"""Virtual buttons that fire the same events as physical presses."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import TplinkButtonsConfigEntry
from .const import BUTTONS
from .coordinator import TplinkButtonsCoordinator
from .entity import build_device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TplinkButtonsConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        TplinkVirtualButton(coordinator, button) for button in BUTTONS
    )


class TplinkVirtualButton(ButtonEntity):
    """Pressing this in HA fires the matching press event (virtual: true)."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self, coordinator: TplinkButtonsCoordinator, button: str
    ) -> None:
        self._coordinator = coordinator
        self._button = button
        self._attr_translation_key = f"press_{button}"
        self._attr_unique_id = f"{coordinator.device.device_id}_press_{button}"
        self._attr_device_info = build_device_info(coordinator)

    async def async_press(self) -> None:
        self._coordinator.simulate_press(self._button)
