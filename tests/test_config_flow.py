"""Config flow tests with a faked kasa device."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.tplink_buttons.const import DOMAIN

HOST = "127.0.0.42"
CONNECTION_PARAMS = {
    "device_family": "SMART.TAPOSWITCH",
    "encryption_type": "KLAP",
    "https": False,
    "login_version": 2,
}


def _fake_device() -> SimpleNamespace:
    return SimpleNamespace(
        alias="Fake Switch",
        model="TS25",
        mac="AA:BB:CC:DD:EE:FF",
        device_id="FAKEDEVICEID",
        credentials_hash="hash==",
        config=SimpleNamespace(
            connection_type=SimpleNamespace(to_dict=lambda: CONNECTION_PARAMS)
        ),
        update=AsyncMock(),
        disconnect=AsyncMock(),
    )


@pytest.fixture
def fake_kasa():
    device = _fake_device()
    with (
        patch(
            "custom_components.tplink_buttons.config_flow.Device.connect",
            AsyncMock(return_value=device),
        ),
        patch(
            "custom_components.tplink_buttons.config_flow.Discover.discover_single",
            AsyncMock(return_value=device),
        ),
    ):
        yield device


async def test_manual_flow(hass: HomeAssistant, fake_kasa) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] == "menu"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "manual"}
    )
    assert result["type"] == "form"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"host": HOST, "username": "user@example.com", "password": "pw"},
    )
    assert result["type"] == "create_entry"
    assert result["title"] == "Fake Switch"
    assert result["data"]["device_config"]["host"] == HOST
    assert result["data"]["device_config"]["connection_type"] == CONNECTION_PARAMS
    assert result["data"]["mac"] == "AA:BB:CC:DD:EE:FF"


async def test_existing_flow_borrows_core_tplink_entry(
    hass: HomeAssistant, fake_kasa
) -> None:
    source = MockConfigEntry(
        domain="tplink",
        title="SWITCH X TS25",
        data={
            "host": HOST,
            "connection_parameters": CONNECTION_PARAMS,
            "credentials_hash": "hash==",
            "uses_http": True,
        },
    )
    source.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "existing"}
    )
    assert result["type"] == "form"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"source_entry": source.entry_id}
    )
    assert result["type"] == "create_entry"
    assert result["data"]["device_config"]["host"] == HOST
    assert result["data"]["device_config"]["credentials_hash"] == "hash=="


async def test_existing_flow_aborts_without_tplink_entries(
    hass: HomeAssistant,
) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "existing"}
    )
    assert result["type"] == "abort"
    assert result["reason"] == "no_tplink_entries"


async def test_duplicate_device_aborts(hass: HomeAssistant, fake_kasa) -> None:
    MockConfigEntry(domain=DOMAIN, unique_id="FAKEDEVICEID").add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "manual"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"host": HOST, "username": "user@example.com", "password": "pw"},
    )
    assert result["type"] == "abort"
    assert result["reason"] == "already_configured"


def _existing_entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="FAKEDEVICEID",
        title="Existing switch",
        data={
            "device_config": {
                "host": HOST,
                "connection_type": CONNECTION_PARAMS,
                "credentials_hash": "hash==",
                "uses_http": True,
            },
            "mac": "AA:BB:CC:DD:EE:FF",
            "model": "TS25",
            "core_entities_hidden": True,
        },
        options={"mode": "dial", "poll_interval": 1.5},
    )
    entry.add_to_hass(hass)
    return entry


async def test_reconfigure_preserves_entry_credentials_and_options(
    hass: HomeAssistant, fake_kasa
) -> None:
    entry = _existing_entry(hass)
    old_data, old_options = dict(entry.data), dict(entry.options)
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={
            "source": config_entries.SOURCE_RECONFIGURE,
            "entry_id": entry.entry_id,
        },
    )
    assert result["type"] == "form"
    assert result["step_id"] == "reconfigure"
    new_host = "127.0.0.43"
    with patch.object(hass.config_entries, "async_reload", return_value=True) as reload:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"host": new_host}
        )
        await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"
    assert result["type"] == "abort"
    assert hass.config_entries.async_entries(DOMAIN) == [entry]
    assert entry.unique_id == "FAKEDEVICEID"
    assert entry.title == "Existing switch"
    assert entry.options == old_options
    assert entry.data == {
        **old_data,
        "device_config": {**old_data["device_config"], "host": new_host},
    }
    reload.assert_awaited_once_with(entry.entry_id)
    fake_kasa.disconnect.assert_awaited_once()


@pytest.mark.parametrize("failure", ["wrong_device", "authentication", "timeout"])
async def test_reconfigure_failures_do_not_change_existing_entry(
    hass: HomeAssistant, fake_kasa, failure: str
) -> None:
    from kasa import AuthenticationError

    entry = _existing_entry(hass)
    old_data, old_options = dict(entry.data), dict(entry.options)
    if failure == "wrong_device":
        fake_kasa.device_id = "ANOTHER_DEVICE"
    elif failure == "authentication":
        fake_kasa.update.side_effect = AuthenticationError("synthetic authentication")
    else:
        fake_kasa.update.side_effect = TimeoutError
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={
            "source": config_entries.SOURCE_RECONFIGURE,
            "entry_id": entry.entry_id,
        },
    )
    with patch.object(hass.config_entries, "async_reload", return_value=True) as reload:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"host": "127.0.0.43"}
        )
        await hass.async_block_till_done()
    assert result["type"] == "form"
    assert result["errors"] == {
        "base": {"authentication": "invalid_auth", "timeout": "cannot_connect"}.get(
            failure, failure
        )
    }
    assert entry.data == old_data
    assert entry.options == old_options
    reload.assert_not_called()
    fake_kasa.disconnect.assert_awaited_once()
