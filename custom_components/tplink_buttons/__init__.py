"""TP-Link Switch Buttons: use disconnected TS25 dimmers as button pads."""

from __future__ import annotations

from kasa import AuthenticationError, Device, DeviceConfig, KasaException

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady

from .const import CONF_DEVICE_CONFIG
from .coordinator import TplinkButtonsCoordinator

PLATFORMS = [Platform.BINARY_SENSOR, Platform.EVENT, Platform.SENSOR]

type TplinkButtonsConfigEntry = ConfigEntry[TplinkButtonsCoordinator]


async def async_setup_entry(
    hass: HomeAssistant, entry: TplinkButtonsConfigEntry
) -> bool:
    """Connect to the switch and start the polling coordinator."""
    config = DeviceConfig.from_dict(entry.data[CONF_DEVICE_CONFIG])
    try:
        device = await Device.connect(config=config)
        await device.update()
    except AuthenticationError as ex:
        raise ConfigEntryAuthFailed(
            f"Authentication failed for {config.host}"
        ) from ex
    except (KasaException, TimeoutError) as ex:
        raise ConfigEntryNotReady(f"Unable to connect to {config.host}") from ex

    coordinator = TplinkButtonsCoordinator(hass, entry, device)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(
    hass: HomeAssistant, entry: TplinkButtonsConfigEntry
) -> None:
    """Reload the entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(
    hass: HomeAssistant, entry: TplinkButtonsConfigEntry
) -> bool:
    """Disconnect from the switch."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    await entry.runtime_data.device.disconnect()
    return unload_ok
