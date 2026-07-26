"""TP-Link Switch Buttons: use disconnected TS25 dimmers as button pads."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from kasa import AuthenticationError, Device, DeviceConfig, KasaException

from .const import CONF_DEVICE_CONFIG, CONF_MODE, DEFAULT_MODE, MODE_DIAL
from .coordinator import TplinkButtonsCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.SENSOR]

# Core tplink entity domains that only make sense when the switch drives a
# real light; hidden on first setup so the device stops looking like a light.
_CORE_DOMAINS_TO_HIDE = ("light", "number", "select")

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
    # Press detection must run even with no entities subscribed (in buttons
    # mode nothing consumes coordinator data), and a DataUpdateCoordinator
    # only polls while it has listeners — so hold one open for the entry's
    # lifetime.
    entry.async_on_unload(coordinator.async_add_listener(lambda: None))

    _async_cleanup_stale_entities(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _async_hide_core_entities(hass, entry)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


def _async_cleanup_stale_entities(
    hass: HomeAssistant, entry: TplinkButtonsConfigEntry
) -> None:
    """Drop registry entries for entities this entry no longer provides.

    The event entities were replaced by device triggers, and the state
    sensors only exist in dial mode.
    """
    keep_domains = {"button"}
    if entry.options.get(CONF_MODE, DEFAULT_MODE) == MODE_DIAL:
        keep_domains |= {"sensor", "binary_sensor"}
    ent_reg = er.async_get(hass)
    for ent in er.async_entries_for_config_entry(ent_reg, entry.entry_id):
        if ent.domain not in keep_domains:
            _LOGGER.debug("Removing stale entity %s", ent.entity_id)
            ent_reg.async_remove(ent.entity_id)


def _async_hide_core_entities(
    hass: HomeAssistant, entry: TplinkButtonsConfigEntry
) -> None:
    """Disable the core tplink light/number/select entities for this switch.

    Runs once per config entry. The light entity would otherwise be grouped
    with real lights by area cards, voice assistants, and light automations.
    """
    if entry.data.get("core_entities_hidden") or not entry.data.get("mac"):
        return

    device = dr.async_get(hass).async_get_device(
        connections={
            (dr.CONNECTION_NETWORK_MAC, dr.format_mac(entry.data["mac"]))
        }
    )
    if device is None:
        return

    ent_reg = er.async_get(hass)
    touched_entries: set[str] = set()
    for ent in er.async_entries_for_device(ent_reg, device.id):
        if ent.platform == "tplink" and ent.domain in _CORE_DOMAINS_TO_HIDE:
            _LOGGER.debug("Disabling core tplink entity %s", ent.entity_id)
            ent_reg.async_update_entity(
                ent.entity_id, disabled_by=er.RegistryEntryDisabler.INTEGRATION
            )
            if ent.config_entry_id:
                touched_entries.add(ent.config_entry_id)

    # Record completion first: updating our own entry must not re-trigger
    # this (the update listener is registered after setup), and the user
    # stays free to re-enable entities later without us re-disabling them.
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, "core_entities_hidden": True}
    )
    for entry_id in touched_entries:
        hass.async_create_task(hass.config_entries.async_reload(entry_id))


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
