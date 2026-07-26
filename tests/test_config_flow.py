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
