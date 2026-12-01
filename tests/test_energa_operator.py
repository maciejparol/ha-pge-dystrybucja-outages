"""Tests for Energa Operator as an operator."""

from collections.abc import Iterator
from dataclasses import dataclass, replace
from datetime import datetime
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
from custom_components.poland_power_outages.operators.energa.api import EnergaClient
from custom_components.poland_power_outages.operators.energa.models import (
    EnergaFeed,
    parse_feed,
)
from custom_components.poland_power_outages.operators.energa.operator import (
    Energa,
    classify_outage,
)

from .conftest import get_state, load_fixture, setup_entry

PLANNED = "7d1c0a52-3f4e-4b1a-9c6d-2e8f5a7b9c01"
FAILURE = "5b8e2d47-61a9-4f03-8d2c-7a1e9f4c3b02"
NEIGHBOUR = "c3f9a8e1-2b7d-4e56-a0c4-9d8b1e2f3a03"
# 2026-12-04 09:00 in Warsaw: the planned outage at Pino Guowo 33 is on.
DURING_OUTAGE = "2026-12-04T08:00:00+00:00"

PINO_GUOWO_33 = Location(
    city="Pino Guowo",
    city_id="9000625",
    commune_id="903405",
    house_number="33",
    commune="Stemin",
)


def feed(version: str | None = "v1") -> EnergaFeed:
    return parse_feed(load_fixture("energa/list.json"), datetime.now(TIMEZONE), version)


@dataclass
class Service:
    """The mocked methods of Energa's client."""

    version: AsyncMock
    feed: AsyncMock


@pytest.fixture
def service() -> Iterator[Service]:
    """Answer as Energa's service does: the page names version v1."""

    async def get_feed(_client: EnergaClient, version: str | None) -> EnergaFeed:
        return feed(version)

    with (
        patch.object(
            EnergaClient, "async_get_version", autospec=True, return_value="v1"
        ) as version,
        patch.object(
            EnergaClient, "async_get_feed", autospec=True, side_effect=get_feed
        ) as get,
    ):
        yield Service(version, get)


@pytest.fixture
def operator() -> Energa:
    return Energa(AsyncMock(spec=ClientSession), "Test/1.0")


@pytest.mark.parametrize(
    ("location", "expected"),
    [
        (PINO_GUOWO_33, {PLANNED: Proximity.ADDRESS, FAILURE: Proximity.SAME_LOCALITY}),
        (
            replace(PINO_GUOWO_33, city="Pino Promki", house_number="1"),
            {PLANNED: Proximity.SAME_COMMUNE, FAILURE: Proximity.LOCALITY},
        ),
        # Without its commune's name, the county alone decides.
        (
            replace(PINO_GUOWO_33, commune=None),
            {
                PLANNED: Proximity.ADDRESS,
                FAILURE: Proximity.SAME_LOCALITY,
                NEIGHBOUR: Proximity.SAME_COMMUNE,
            },
        ),
        (replace(PINO_GUOWO_33, commune_id=None), {}),
    ],
)
def test_classify(location: Location, expected: dict[str, Proximity]) -> None:
    found = {
        outage.id: proximity
        for outage in feed().outages
        if (proximity := classify_outage(outage, location)) is not None
    }
    assert found == expected


async def test_watch(operator: Energa, service: Service) -> None:
    watch = operator.watch(PINO_GUOWO_33, {})
    report = await watch.async_update()
    assert [(m.outage.id, m.proximity) for m in report.outages] == [
        (PLANNED, Proximity.ADDRESS),
        (FAILURE, Proximity.SAME_LOCALITY),
    ]
    assert report.coverage is Coverage.SERVED
    assert report.area == Area("Stemin", AreaKind.COMMUNE)
    assert report.published == 4
    assert report.skipped == 1
    assert watch.state == {"county_seen": True}
    outage = report.outages[0].outage
    assert outage.description.startswith("Pino Guowo 31, 33")
    assert outage.region_name == "Kukki"


async def test_county_not_seen_yet(operator: Energa, service: Service) -> None:
    elsewhere = replace(PINO_GUOWO_33, commune_id="990101", commune="Kukki")
    watch = operator.watch(elsewhere, {})
    report = await watch.async_update()
    assert report.coverage is Coverage.UNKNOWN
    assert report.outages == ()
    assert watch.state == {"county_seen": False}

    resumed = operator.watch(elsewhere, {"county_seen": True})
    assert (await resumed.async_update()).coverage is Coverage.SERVED


async def test_list_is_shared_and_read_when_it_changes(
    operator: Energa, service: Service, freezer: FrozenDateTimeFactory
) -> None:
    await operator.watch(PINO_GUOWO_33, {}).async_update()
    await operator.watch(PINO_GUOWO_33, {}).async_update()
    assert service.version.await_count == 1
    assert service.feed.await_count == 1

    freezer.tick(300)
    await operator.watch(PINO_GUOWO_33, {}).async_update()
    assert service.version.await_count == 2
    assert service.feed.await_count == 1

    freezer.tick(300)
    service.version.return_value = "v2"
    await operator.watch(PINO_GUOWO_33, {}).async_update()
    assert service.feed.await_count == 2

    freezer.tick(300)
    service.version.return_value = None
    await operator.watch(PINO_GUOWO_33, {}).async_update()
    assert service.feed.call_args.args[1:] == (None,)


async def test_serves(operator: Energa, service: Service) -> None:
    assert await operator.async_serves(PINO_GUOWO_33) is True
    assert (
        await operator.async_serves(replace(PINO_GUOWO_33, city="Kukki Małe")) is None
    )


async def test_check(operator: Energa) -> None:
    with patch.object(EnergaClient, "async_check", autospec=True) as check:
        await operator.async_check()
    assert check.called


async def test_watched_in_home_assistant(
    hass: HomeAssistant,
    warsaw: None,
    freezer: FrozenDateTimeFactory,
    service: Service,
) -> None:
    freezer.move_to(DURING_OUTAGE)
    data: dict[str, Any] = {
        "operator": "energa",
        "city": "Pino Guowo",
        "city_id": "9000625",
        "commune_id": "903405",
        "commune": "Stemin",
        "street": None,
        "street_id": None,
        "house_number": "33",
    }
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Pino Guowo 33",
        data=data,
        options=dict(DEFAULT_OPTIONS),
    )
    await setup_entry(hass, entry)

    outage = get_state(hass, "binary_sensor.pino_guowo_33_power_outage")
    assert outage.state == "on"
    assert outage.attributes["outage_id"] == PLANNED
    assert outage.attributes["kind"] == "planned"
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.entry_id), entry.entry_id
    )
    assert device is not None
    assert (device.manufacturer, device.model) == ("Energa Operator", "Stemin")
    assert not ir.async_get(hass).async_get_issue(
        DOMAIN, f"region_unknown_{entry.entry_id}"
    )
