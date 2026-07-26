"""Brightness sensor (useful in dial mode)."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import TplinkButtonsConfigEntry
from .coordinator import TplinkButtonsCoordinator
from .entity import build_device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TplinkButtonsConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([TplinkBrightnessSensor(entry.runtime_data)])


class TplinkBrightnessSensor(
    CoordinatorEntity[TplinkButtonsCoordinator], SensorEntity
):
    """The switch's stored brightness. In buttons mode this sits at the
    anchor value between presses; in dial mode it tracks the dial."""

    _attr_has_entity_name = True
    _attr_translation_key = "brightness"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: TplinkButtonsCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_device_info = build_device_info(coordinator)
        self._attr_unique_id = f"{coordinator.device.device_id}_brightness"

    @property
    def native_value(self) -> int:
        return self.coordinator.data.brightness
