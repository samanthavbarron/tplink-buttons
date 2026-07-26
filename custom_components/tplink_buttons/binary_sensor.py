"""On/off state sensor (useful in dial mode)."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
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
    async_add_entities([TplinkPowerSensor(entry.runtime_data)])


class TplinkPowerSensor(
    CoordinatorEntity[TplinkButtonsCoordinator], BinarySensorEntity
):
    """The switch's on/off state. In buttons mode this sits at 'on'
    between presses; in dial mode it tracks the physical toggle."""

    _attr_has_entity_name = True
    _attr_translation_key = "power"
    _attr_device_class = BinarySensorDeviceClass.POWER

    def __init__(self, coordinator: TplinkButtonsCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_device_info = build_device_info(coordinator)
        self._attr_unique_id = f"{coordinator.device.device_id}_power"

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.is_on
