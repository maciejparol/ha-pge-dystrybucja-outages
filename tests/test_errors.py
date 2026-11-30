"""Tests for feed failures, unknown regions and cleanup."""

from datetime import timedelta
from unittest.mock import AsyncMock

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.poland_power_outages.const import DEFAULT_OPTIONS, DOMAIN
from custom_components.poland_power_outages.operators.pge.api import (
    PgeDystrybucjaBlockedError,
    PgeDystrybucjaConnectionError,
)
from custom_components.poland_power_outages.operators.pge.const import (
    UNKNOWN_REGION_UPDATE_INTERVAL,
)

from .conftest import DURING_FAILURE, get_state, setup_entry

OUTAGE = "binary_sensor.pino_guowo_33_power_outage"


async def poll(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.tick(timedelta(minutes=5))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_blocked_at_startup(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_client: AsyncMock,
    config_entry: MockConfigEntry,
) -> None:
    freezer.move_to(DURING_FAILURE)
    mock_client.side_effect = PgeDystrybucjaBlockedError("HTTP 403")
    await setup_entry(hass, config_entry)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY
    assert ir.async_get(hass).async_get_issue(DOMAIN, "feed_blocked_pge")


async def test_outage_and_recovery(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    mock_client: AsyncMock,
) -> None:
    working = mock_client.side_effect
    mock_client.side_effect = PgeDystrybucjaBlockedError("HTML")
    await poll(hass, freezer)
    assert get_state(hass, OUTAGE).state == "unavailable"
    assert ir.async_get(hass).async_get_issue(DOMAIN, "feed_blocked_pge")

    mock_client.side_effect = PgeDystrybucjaConnectionError("timeout")
    await poll(hass, freezer)
    assert get_state(hass, OUTAGE).state == "unavailable"

    mock_client.side_effect = working
    await poll(hass, freezer)
    assert get_state(hass, OUTAGE).state == "on"
    assert not ir.async_get(hass).async_get_issue(DOMAIN, "feed_blocked_pge")


async def test_address_outside_pge(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_client: AsyncMock,
) -> None:
    freezer.move_to(DURING_FAILURE)
    danany = MockConfigEntry(
        domain=DOMAIN,
        title="Danany, Momek 1",
        data={
            "operator": "pge",
            "city": "Danany",
            "city_id": "8743352",
            "commune_id": "876708",
            "street": "Momek",
            "street_id": "82702",
            "house_number": "1",
        },
        options=dict(DEFAULT_OPTIONS),
    )
    await setup_entry(hass, danany)

    assert danany.state is ConfigEntryState.LOADED
    assert get_state(hass, "binary_sensor.danany_momek_1_power_outage").state == "off"
    issue_id = f"region_unknown_{danany.entry_id}"
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
    assert issue is not None
    assert issue.translation_placeholders == {
        "location": "Danany, Momek 1",
        "operator": "PGE Dystrybucja",
    }
    assert danany.runtime_data.update_interval == UNKNOWN_REGION_UPDATE_INTERVAL

    # Each check downloads the national list: back off, up to 6 hours.
    for minutes in (60, 120, 240, 360, 360):
        freezer.tick(danany.runtime_data.update_interval)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        assert danany.runtime_data.update_interval == timedelta(minutes=minutes)
    assert mock_client.call_args.args[1:] == (None,)

    assert await hass.config_entries.async_remove(danany.entry_id)
    await hass.async_block_till_done()
    assert not ir.async_get(hass).async_get_issue(DOMAIN, issue_id)


async def test_region_is_remembered_and_verified_daily(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    mock_client: AsyncMock,
) -> None:
    assert await hass.config_entries.async_reload(loaded_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_client.call_args.args[1:] == ("21",)

    freezer.tick(timedelta(days=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert mock_client.call_args.args[1:] == (None,)


async def test_removal_forgets_history(
    hass: HomeAssistant,
    loaded_entry: MockConfigEntry,
    hass_storage: dict[str, object],
) -> None:
    key = f"{DOMAIN}.{loaded_entry.entry_id}"
    assert hass_storage[key]["data"]["watch"]["region_id"] == "21"  # type: ignore[index]
    assert await hass.config_entries.async_remove(loaded_entry.entry_id)
    await hass.async_block_till_done()
    assert key not in hass_storage


async def test_options_drop_entities_of_unwanted_kinds(
    hass: HomeAssistant, loaded_entry: MockConfigEntry
) -> None:
    registry = er.async_get(hass)
    assert registry.async_get("binary_sensor.pino_guowo_33_planned_outage")
    hass.config_entries.async_update_entry(
        loaded_entry, options=loaded_entry.options | {"outage_kinds": ["failure"]}
    )
    assert await hass.config_entries.async_reload(loaded_entry.entry_id)
    await hass.async_block_till_done()
    assert registry.async_get("binary_sensor.pino_guowo_33_planned_outage") is None
    assert registry.async_get("sensor.pino_guowo_33_next_planned_outage") is None
    assert registry.async_get("binary_sensor.pino_guowo_33_power_failure")
