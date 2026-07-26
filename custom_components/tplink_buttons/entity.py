"""Shared entity helpers."""

from __future__ import annotations

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo

from .const import DOMAIN
from .coordinator import TplinkButtonsCoordinator


def build_device_info(coordinator: TplinkButtonsCoordinator) -> DeviceInfo:
    """Device info matching the switch; the MAC connection merges this with
    the device created by the core tplink integration, if present."""
    device = coordinator.device
    connections = set()
    if device.mac:
        connections.add((dr.CONNECTION_NETWORK_MAC, dr.format_mac(device.mac)))
    return DeviceInfo(
        connections=connections,
        identifiers={(DOMAIN, device.device_id)},
        manufacturer="TP-Link",
        model=device.model,
        name=device.alias,
    )
