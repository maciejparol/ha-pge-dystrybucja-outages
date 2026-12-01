"""Tests for diagnostics."""

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.poland_power_outages.diagnostics import (
    async_get_config_entry_diagnostics,
)

REDACTED = "**REDACTED**"


async def test_diagnostics(hass: HomeAssistant, loaded_entry: MockConfigEntry) -> None:
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)

    entry = diagnostics["entry"]
    assert entry["title"] == REDACTED
    assert entry["unique_id"] == REDACTED
    assert entry["data"]["house_number"] == REDACTED
    assert entry["data"]["latitude"] == REDACTED
    assert entry["data"]["city"] == "Pino Guowo"
    assert diagnostics["last_update_success"]
    assert diagnostics["feed"]["published_outages"] > 800
    reported = {o["id"]: o for o in diagnostics["reported_outages"]}
    assert reported["641927"]["proximity"] == "address"
