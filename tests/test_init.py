"""Tests for setting up a location and its entities."""

from datetime import timedelta
from unittest.mock import AsyncMock

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, issue_registry as ir
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.pge_dystrybucja_outages.const import DOMAIN

from .conftest import get_state

PREFIX = "pino_guowo_33"


async def test_setup_during_failure(
    hass: HomeAssistant, loaded_entry: MockConfigEntry, mock_client: AsyncMock
) -> None:
    assert loaded_entry.state is ConfigEntryState.LOADED

    outage = get_state(hass, f"binary_sensor.{PREFIX}_power_outage")
    assert outage.state == "on"
    assert outage.attributes["kind"] == "failure"
    assert outage.attributes["proximity"] == "address"
    assert outage.attributes["outage_id"] == 641927
    assert outage.attributes["device_class"] == "problem"

    assert get_state(hass, f"binary_sensor.{PREFIX}_power_failure").state == "on"
    assert get_state(hass, f"binary_sensor.{PREFIX}_planned_outage").state == "off"
    restoration = get_state(hass, f"sensor.{PREFIX}_expected_power_restoration")
    assert restoration.state == "2026-11-30T08:00:00+00:00"
    assert get_state(hass, f"sensor.{PREFIX}_active_failures").state == "1"
    assert get_state(hass, f"calendar.{PREFIX}_outages").state == "on"

    # The region was learned from the national feed.
    assert mock_client.call_args.args[1:] == (None,)
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, loaded_entry.entry_id), loaded_entry.entry_id
    )
    assert device is not None
    assert device.model == "Trynina-Steno"


async def test_state_follows_the_window_without_polling(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
) -> None:
    freezer.move_to("2026-11-30T08:00:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert get_state(hass, f"binary_sensor.{PREFIX}_power_outage").state == "off"
    restoration = get_state(hass, f"sensor.{PREFIX}_expected_power_restoration")
    assert restoration.state == "unknown"


async def test_region_feed_after_learning(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    mock_client: AsyncMock,
) -> None:
    freezer.tick(timedelta(minutes=5))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert mock_client.call_args.args[1:] == ("21",)


async def test_unload(hass: HomeAssistant, loaded_entry: MockConfigEntry) -> None:
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    assert loaded_entry.state is ConfigEntryState.NOT_LOADED
    assert (
        get_state(hass, f"binary_sensor.{PREFIX}_power_outage").state == "unavailable"
    )


async def test_issue_registry_is_clean(
    hass: HomeAssistant, loaded_entry: MockConfigEntry
) -> None:
    assert not ir.async_get(hass).issues
