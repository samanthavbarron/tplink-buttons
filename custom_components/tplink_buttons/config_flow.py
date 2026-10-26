"""Config flow for TP-Link Switch Buttons."""

from __future__ import annotations

import logging
from copy import deepcopy
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback
from kasa import (
    AuthenticationError,
    Device,
    DeviceConfig,
    Discover,
    KasaException,
)

from .const import (
    CONF_ANCHOR_BRIGHTNESS,
    CONF_DEVICE_CONFIG,
    CONF_MODE,
    CONF_POLL_INTERVAL,
    CONF_STEP_SIZE,
    DEFAULT_ANCHOR_BRIGHTNESS,
    DEFAULT_MODE,
    DEFAULT_POLL_INTERVAL,
    DEFAULT_STEP_SIZE,
    DOMAIN,
    MODE_BUTTONS,
    MODE_DIAL,
)

_LOGGER = logging.getLogger(__name__)

MANUAL_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_USERNAME): str,
        vol.Required(CONF_PASSWORD): str,
    }
)


class TplinkButtonsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a switch either by borrowing the core tplink integration's
    connection parameters or by connecting with TP-Link cloud credentials."""

    VERSION = 1

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the address only after authenticating the same physical switch."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            device_config = deepcopy(entry.data[CONF_DEVICE_CONFIG])
            device_config[CONF_HOST] = user_input[CONF_HOST]
            device = None
            try:
                device = await Device.connect(
                    config=DeviceConfig.from_dict(device_config)
                )
                await device.update()
                if device.device_id != entry.unique_id:
                    errors["base"] = "wrong_device"
            except AuthenticationError:
                errors["base"] = "invalid_auth"
            except (KasaException, TimeoutError):
                errors["base"] = "cannot_connect"
            finally:
                if device is not None:
                    await device.disconnect()
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_DEVICE_CONFIG: device_config}
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_HOST): str}),
                {CONF_HOST: entry.data[CONF_DEVICE_CONFIG][CONF_HOST]},
            ),
            errors=errors,
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return self.async_show_menu(
            step_id="user", menu_options=["existing", "manual"]
        )

    async def async_step_existing(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Reuse a device already set up in the core tplink integration."""
        candidates = self._tplink_candidates()
        if not candidates:
            return self.async_abort(reason="no_tplink_entries")

        errors: dict[str, str] = {}
        if user_input is not None:
            source = self.hass.config_entries.async_get_entry(
                user_input["source_entry"]
            )
            if source is not None:
                device_config = {
                    "host": source.data[CONF_HOST],
                    "connection_type": source.data["connection_parameters"],
                    "credentials_hash": source.data.get("credentials_hash"),
                    "uses_http": source.data.get("uses_http", True),
                }
                return await self._validate_and_create(device_config, errors)
            errors["base"] = "cannot_connect"

        return self.async_show_form(
            step_id="existing",
            data_schema=vol.Schema(
                {vol.Required("source_entry"): vol.In(candidates)}
            ),
            errors=errors,
        )

    async def async_step_manual(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Connect directly with TP-Link cloud credentials."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                device = await Discover.discover_single(
                    user_input[CONF_HOST],
                    username=user_input[CONF_USERNAME],
                    password=user_input[CONF_PASSWORD],
                )
                await device.update()
            except AuthenticationError:
                errors["base"] = "invalid_auth"
            except (KasaException, TimeoutError):
                errors["base"] = "cannot_connect"
            else:
                device_config = {
                    "host": user_input[CONF_HOST],
                    "connection_type": device.config.connection_type.to_dict(),
                    "credentials_hash": device.credentials_hash,
                    "uses_http": True,
                }
                await device.disconnect()
                return await self._validate_and_create(device_config, errors)

        return self.async_show_form(
            step_id="manual", data_schema=MANUAL_SCHEMA, errors=errors
        )

    def _tplink_candidates(self) -> dict[str, str]:
        """Core tplink config entries that look usable, minus ones we have."""
        our_hosts = {
            entry.data.get(CONF_DEVICE_CONFIG, {}).get("host")
            for entry in self._async_current_entries()
        }
        candidates = {}
        for entry in self.hass.config_entries.async_entries("tplink"):
            host = entry.data.get(CONF_HOST)
            if (
                host
                and host not in our_hosts
                and entry.data.get("connection_parameters")
            ):
                candidates[entry.entry_id] = f"{entry.title} ({host})"
        return candidates

    async def _validate_and_create(
        self, device_config: dict[str, Any], errors: dict[str, str]
    ) -> ConfigFlowResult:
        try:
            device = await Device.connect(
                config=DeviceConfig.from_dict(device_config)
            )
            await device.update()
        except AuthenticationError:
            errors["base"] = "invalid_auth"
            return self.async_abort(reason="invalid_auth")
        except (KasaException, TimeoutError):
            return self.async_abort(reason="cannot_connect")

        unique_id = device.device_id
        title = device.alias or device_config["host"]
        mac = device.mac
        model = device.model
        await device.disconnect()

        await self.async_set_unique_id(unique_id)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=title,
            data={
                CONF_DEVICE_CONFIG: device_config,
                "mac": mac,
                "model": model,
            },
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return TplinkButtonsOptionsFlow()


class TplinkButtonsOptionsFlow(OptionsFlow):
    """Poll rate, detection mode, and tuning knobs."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        opts = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_POLL_INTERVAL,
                    default=opts.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL),
                ): vol.All(vol.Coerce(float), vol.Range(min=0.2, max=30)),
                vol.Required(
                    CONF_MODE, default=opts.get(CONF_MODE, DEFAULT_MODE)
                ): vol.In([MODE_BUTTONS, MODE_DIAL]),
                vol.Required(
                    CONF_ANCHOR_BRIGHTNESS,
                    default=opts.get(
                        CONF_ANCHOR_BRIGHTNESS, DEFAULT_ANCHOR_BRIGHTNESS
                    ),
                ): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
                vol.Required(
                    CONF_STEP_SIZE,
                    default=opts.get(CONF_STEP_SIZE, DEFAULT_STEP_SIZE),
                ): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
