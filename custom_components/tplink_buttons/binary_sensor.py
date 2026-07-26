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
from .const import MODE_DIAL
from .coordinator import TplinkButtonsCoordinator
from .entity import build_device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TplinkButtonsConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    if coordinator.mode == MODE_DIAL:
        async_add_entities([TplinkPowerSensor(coordinator)])


class TplinkPowerSensor(
    CoordinatorEntity[TplinkButtonsCoordinator], BinarySensorEntity
):
    """The switch's on/off state, tracking the physical toggle.

    Only created in dial mode; in buttons mode it would just sit at 'on'
    between presses."""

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
