"""Tests for the outage calendar."""

from typing import Any, cast

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.poland_power_outages.const import DEFAULT_OPTIONS, DOMAIN

from .conftest import DURING_FAILURE, get_state, setup_entry

pytestmark = pytest.mark.usefixtures("warsaw")


async def get_events(hass: HomeAssistant, entity_id: str) -> list[dict[str, Any]]:
    response = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": entity_id,
            "start_date_time": "2026-11-30T00:00:00+01:00",
            "end_date_time": "2027-01-31T00:00:00+01:00",
        },
        blocking=True,
        return_response=True,
    )
    return cast("dict[str, Any]", response)[entity_id]["events"]  # type: ignore[no-any-return]


def entry(title: str, data: dict[str, Any], **options: Any) -> MockConfigEntry:  # noqa: ANN401
    return MockConfigEntry(
        domain=DOMAIN, title=title, data=data, options=DEFAULT_OPTIONS | options
    )


async def test_failure_in_progress(
    hass: HomeAssistant, loaded_entry: MockConfigEntry
) -> None:
    events = await get_events(hass, "calendar.pino_guowo_33_outages")
    failure = next(e for e in events if e["start"] == "2026-11-30T07:52:48+01:00")
    assert failure["summary"] == "Power failure"
    assert failure["end"] == "2026-11-30T09:00:00+01:00"
    assert failure["description"].startswith("Pino Guowo; Pino-Promki\nPino Guowo: 33")
    state = get_state(hass, "calendar.pino_guowo_33_outages")
    assert state.state == "on"
    assert state.attributes["message"] == "Power failure"


async def test_one_event_per_window(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_client: object
) -> None:
    freezer.move_to(DURING_FAILURE)
    stonowo = {
        "operator": "pge",
        "city": "Stonowo",
        "city_id": "9001199",
        "commune_id": "903603",
        "street": "Chiin",
        "street_id": "90260",
        "house_number": "1",
    }
    await setup_entry(hass, entry("Stonowo, Chiin 1", stonowo))
    events = await get_events(hass, "calendar.stonowo_chiin_1_outages")
    assert [(e["start"], e["end"], e["summary"]) for e in events] == [
        (
            "2026-12-02T08:00:00+01:00",
            "2026-12-02T14:00:00+01:00",
            "Planned power outage",
        ),
        (
            "2026-12-03T08:00:00+01:00",
            "2026-12-03T14:00:00+01:00",
            "Planned power outage",
        ),
    ]
    state = get_state(hass, "calendar.stonowo_chiin_1_outages")
    assert state.state == "off"
    assert state.attributes["start_time"] == "2026-12-02 08:00:00"


async def test_cancelled_outages(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_client: object
) -> None:
    freezer.move_to(DURING_FAILURE)
    zinek = {
        "operator": "pge",
        "city": "Kolonia Zinek",
        "city_id": "9000601",
        "commune_id": "903401",
        "house_number": "10",
    }
    await setup_entry(hass, entry("Kolonia Zinek 10", zinek))
    await setup_entry(hass, entry("Kolonia Zinek 10 (all)", zinek, show_revoked=True))

    hidden = await get_events(hass, "calendar.kolonia_zinek_10_outages")
    shown = await get_events(hass, "calendar.kolonia_zinek_10_all_outages")
    assert [e["summary"] for e in hidden] == ["Planned power outage"]
    assert sorted(e["summary"] for e in shown) == [
        "Cancelled: planned power outage",
        "Planned power outage",
    ]
