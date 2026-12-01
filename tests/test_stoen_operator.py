"""Tests for Stoen Operator as an operator."""

from collections.abc import Iterator
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock, patch

from aiohttp import ClientSession
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, issue_registry as ir
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.poland_power_outages.const import (
    DEFAULT_OPTIONS,
    DOMAIN,
    TIMEZONE,
)
from custom_components.poland_power_outages.matching import Location, Proximity
from custom_components.poland_power_outages.operators import Area, AreaKind, Coverage
from custom_components.poland_power_outages.operators.stoen.api import StoenClient
from custom_components.poland_power_outages.operators.stoen.const import WARSAW_ID
from custom_components.poland_power_outages.operators.stoen.models import (
    StoenList,
    parse_lists,
)
from custom_components.poland_power_outages.operators.stoen.operator import (
    Stoen,
    classify_outage,
)

from .conftest import get_state, load_fixture, setup_entry

PLANNED = "planned-900101"
LIPOWA = "planned-900102"
FAILURE = "failure-7001"
TRIKUTY_FAILURE = "failure-7003"
EXTENSIVE = "failure-7004"
# 2026-12-04 09:00 in Warsaw: the planned outage at Chusany 6C is on.
DURING_OUTAGE = "2026-12-04T08:00:00+00:00"

CHUSANY_6C = Location(
    city="Kukki",
    city_id=WARSAW_ID,
    street="Chusany",
    house_number="6C",
    latitude=10.5,
    longitude=22.5,
)


def outages() -> StoenList:
    failures = [
        *load_fixture("stoen/failures_lv.json")["items"],
        *load_fixture("stoen/failures_hv.json")["items"],
        *load_fixture("stoen/extensive.json")["items"],
    ]
    return parse_lists(
        load_fixture("stoen/planned.json"), failures, datetime.now(TIMEZONE)
    )


@pytest.fixture
def service() -> Iterator[AsyncMock]:
    """Answer as Stoen's portal does."""

    async def get_outages(_client: StoenClient) -> StoenList:
        return outages()

    with patch.object(
        StoenClient, "async_get_outages", autospec=True, side_effect=get_outages
    ) as mock:
        yield mock


@pytest.fixture
def operator() -> Stoen:
    return Stoen(AsyncMock(spec=ClientSession), "Test/1.0")


@pytest.mark.parametrize(
    ("location", "expected"),
    [
        (
            CHUSANY_6C,
            {
                PLANNED: Proximity.ADDRESS,
                FAILURE: Proximity.UNCERTAIN,
                LIPOWA: Proximity.SAME_LOCALITY,
                TRIKUTY_FAILURE: Proximity.SAME_LOCALITY,
                EXTENSIVE: Proximity.SAME_LOCALITY,
            },
        ),
        (
            replace(CHUSANY_6C, house_number="20", latitude=None, longitude=None),
            {
                PLANNED: Proximity.SAME_STREET,
                FAILURE: Proximity.ADDRESS,
                LIPOWA: Proximity.SAME_LOCALITY,
                TRIKUTY_FAILURE: Proximity.SAME_LOCALITY,
                EXTENSIVE: Proximity.SAME_LOCALITY,
            },
        ),
        # The register writes "Aleja Lipowa", Stoen "al. Aleja Lipowa".
        (
            replace(CHUSANY_6C, street="Aleja Lipowa", house_number="10"),
            {
                PLANNED: Proximity.SAME_LOCALITY,
                FAILURE: Proximity.UNCERTAIN,
                LIPOWA: Proximity.ADDRESS,
                TRIKUTY_FAILURE: Proximity.SAME_LOCALITY,
                EXTENSIVE: Proximity.SAME_LOCALITY,
            },
        ),
        (replace(CHUSANY_6C, city_id="9000625"), {}),
    ],
)
def test_classify(location: Location, expected: dict[str, Proximity]) -> None:
    found = {
        outage.id: proximity
        for outage in outages().outages
        if (proximity := classify_outage(outage, location)) is not None
    }
    assert found == expected


async def test_watch(operator: Stoen, service: AsyncMock) -> None:
    watch = operator.watch(CHUSANY_6C, {})
    report = await watch.async_update()
    assert [m.outage.id for m in report.outages][:2] == [PLANNED, FAILURE]
    assert report.coverage is Coverage.SERVED
    assert report.area == Area("Kukki", AreaKind.COMMUNE)
    assert report.page == "https://awaria.stoen.pl/public/22.5/10.5"
    assert (report.published, report.skipped) == (5, 2)
    assert watch.state == {}
    planned = report.outages[0].outage
    assert [address.street for address in planned.addresses] == ["Chusany", "Trikuty"]
    assert planned.addresses[0].city_id == WARSAW_ID


async def test_outside_warsaw(operator: Stoen, service: AsyncMock) -> None:
    elsewhere = replace(CHUSANY_6C, city_id="9000625", latitude=None)
    report = await operator.watch(elsewhere, {}).async_update()
    assert report.coverage is Coverage.NOT_SERVED
    assert report.outages == ()
    assert report.area is None
    assert report.page == "https://awaria.stoen.pl/public/planned"


async def test_list_is_shared(
    operator: Stoen, service: AsyncMock, freezer: FrozenDateTimeFactory
) -> None:
    await operator.watch(CHUSANY_6C, {}).async_update()
    await operator.watch(CHUSANY_6C, {}).async_update()
    assert service.await_count == 1
    freezer.tick(timedelta(minutes=5))
    await operator.watch(CHUSANY_6C, {}).async_update()
    assert service.await_count == 2


async def test_serves(operator: Stoen) -> None:
    assert await operator.async_serves(CHUSANY_6C) is True
    assert await operator.async_serves(replace(CHUSANY_6C, city_id="9000625")) is False


async def test_check(operator: Stoen) -> None:
    with patch.object(StoenClient, "async_check", autospec=True) as check:
        await operator.async_check()
    assert check.called


async def test_watched_in_home_assistant(
    hass: HomeAssistant,
    warsaw: None,
    freezer: FrozenDateTimeFactory,
    service: AsyncMock,
) -> None:
    freezer.move_to(DURING_OUTAGE)
    data: dict[str, Any] = {
        "operator": "stoen",
        "city": "Kukki",
        "city_id": WARSAW_ID,
        "commune_id": "146501",
        "commune": "Kukki",
        "street": "Chusany",
        "street_id": "90452",
        "house_number": "6C",
    }
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Kukki, Chusany 6C",
        data=data,
        options=dict(DEFAULT_OPTIONS),
    )
    await setup_entry(hass, entry)

    outage = get_state(hass, "binary_sensor.kukki_chusany_6c_power_outage")
    assert outage.state == "on"
    assert outage.attributes["outage_id"] == PLANNED
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.entry_id), entry.entry_id
    )
    assert device is not None
    assert (device.manufacturer, device.model) == ("Stoen Operator", "Kukki")
    assert not ir.async_get(hass).async_get_issue(
        DOMAIN, f"not_served_{entry.entry_id}"
    )
