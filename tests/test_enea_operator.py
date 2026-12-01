"""Tests for Enea Operator as an operator."""

from collections.abc import Iterator
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock, patch

from aiohttp import ClientSession
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.poland_power_outages.const import (
    DEFAULT_OPTIONS,
    DOMAIN,
    TIMEZONE,
)
from custom_components.poland_power_outages.matching import Location, Proximity
from custom_components.poland_power_outages.models import OutageKind
from custom_components.poland_power_outages.operators import Area, AreaKind, Coverage
from custom_components.poland_power_outages.operators.enea.api import EneaClient
from custom_components.poland_power_outages.operators.enea.models import (
    EneaList,
    parse_page,
)
from custom_components.poland_power_outages.operators.enea.operator import Enea

from .conftest import FIXTURES, get_state, setup_entry

PLANNED = "1cbcc72c-161d-432e-aa61-c4876070ac4e"
LATER = "9e94b580-4740-4fa7-b61e-5e89a547fcc1"
CANCELLED = "36690f60-11fc-43f1-ad8d-70853148167a"
FAILURE = "911e36b6-56c4-40ac-9c1a-151f0ebf2292"
# 2026-12-04 09:00 in Warsaw: the planned outage at Chusany 5 is on.
DURING_OUTAGE = "2026-12-04T08:00:00+00:00"
LABEL = "Pino Guowo, Stemin, 2026-12-04: Pino Guowo: ul. Chusany od 1 do 25."

CHUSANY_5 = Location(
    city="Pino Guowo",
    city_id="9000625",
    commune_id="903405",
    street="Chusany",
    house_number="5",
    commune="Stemin",
)


def outages(kind: OutageKind) -> EneaList:
    name = "planned" if kind is OutageKind.PLANNED else "failures"
    page = (FIXTURES / f"enea/{name}.html").read_text(encoding="utf-8")
    return parse_page(page, kind, datetime.now(TIMEZONE))


@dataclass
class Service:
    """The mocked methods of Enea's client."""

    outages: AsyncMock
    search: AsyncMock


@pytest.fixture
def service() -> Iterator[Service]:
    """Answer as Enea's service does: Pino Guowo is in district 12."""

    async def get_outages(
        _client: EneaClient, district: int, kind: OutageKind
    ) -> EneaList:
        if district == 12:
            return outages(kind)
        return EneaList((), 0, datetime.now(TIMEZONE))

    async def search(
        _client: EneaClient, term: str, district: int | None = None
    ) -> list[str]:
        if term == "Pino Guowo" and district in {None, 12}:
            return [LABEL]
        return []

    with (
        patch.object(
            EneaClient, "async_get_outages", autospec=True, side_effect=get_outages
        ) as get,
        patch.object(
            EneaClient, "async_search", autospec=True, side_effect=search
        ) as find,
    ):
        yield Service(get, find)


@pytest.fixture
def operator() -> Enea:
    return Enea(AsyncMock(spec=ClientSession), "Test/1.0")


async def test_watch(
    operator: Enea, service: Service, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(DURING_OUTAGE)
    watch = operator.watch(CHUSANY_5, {})
    report = await watch.async_update()
    assert [(m.outage.id, m.proximity) for m in report.outages] == [
        (PLANNED, Proximity.ADDRESS),
        (FAILURE, Proximity.ADDRESS),
        (LATER, Proximity.UNCERTAIN),
    ]
    assert report.coverage is Coverage.SERVED
    assert report.area == Area("Opalenica", AreaKind.REGION)
    assert report.page == "https://wylaczenia.operator.enea.pl/index.php?rejon=12"
    assert (report.published, report.skipped) == (5, 1)
    failure = report.outages[1].outage
    assert failure.kind is OutageKind.FAILURE
    assert failure.start == datetime(2026, 12, 4, 9, 0, tzinfo=TIMEZONE)
    assert failure.end == datetime(2026, 12, 4, 13, 0, tzinfo=TIMEZONE)
    assert failure.region_name == "Pino Guowo"
    assert watch.state["district"] == 12

    # The failure keeps the moment it was first seen.
    freezer.tick(timedelta(hours=1))
    resumed = operator.watch(CHUSANY_5, watch.state)
    again = await resumed.async_update()
    assert again.outages[1].outage.start == failure.start
    # Past its expected end, a failure still listed goes on without an end.
    freezer.tick(timedelta(hours=4))
    later = await resumed.async_update()
    assert later.outages[1].outage.end is None


async def test_cancelled_outage_is_revoked(operator: Enea, service: Service) -> None:
    location = replace(
        CHUSANY_5, city="Pino Promki", street="Akacjowa", house_number="1"
    )
    report = await operator.watch(location, {"district": 12}).async_update()
    ((matched),) = report.outages
    assert matched.outage.id == CANCELLED
    assert matched.outage.revoked


async def test_district_by_commune(operator: Enea, service: Service) -> None:
    """A locality that no planned outage names is found by its commune."""

    async def search(
        _client: EneaClient, term: str, district: int | None = None
    ) -> list[str]:
        return [LABEL] if term == "Stemin" and district in {None, 12} else []

    service.search.side_effect = search
    location = replace(CHUSANY_5, city="Kępa")
    watch = operator.watch(location, {})
    await watch.async_update()
    assert watch.state["district"] == 12


async def test_district_by_failures(operator: Enea, service: Service) -> None:
    """Without planned outages, the districts' failures tell."""
    service.search.side_effect = None
    service.search.return_value = []
    watch = operator.watch(CHUSANY_5, {})
    report = await watch.async_update()
    assert watch.state["district"] == 12
    assert report.coverage is Coverage.SERVED


async def test_district_unknown(operator: Enea, service: Service) -> None:
    service.search.side_effect = None
    service.search.return_value = []
    watch = operator.watch(replace(CHUSANY_5, city="Kępa", commune="Kukki"), {})
    intervals = []
    for _ in range(6):
        report = await watch.async_update()
        assert report.coverage is Coverage.UNKNOWN
        intervals.append(report.next_update)
    assert intervals == [
        timedelta(minutes=30),
        timedelta(hours=1),
        timedelta(hours=2),
        timedelta(hours=4),
        timedelta(hours=6),
        timedelta(hours=6),
    ]
    assert watch.state["district"] is None


async def test_corrupt_state(operator: Enea, service: Service) -> None:
    watch = operator.watch(CHUSANY_5, {"district": 99, "failures_seen": "x"})
    assert watch.state == {"district": None, "failures_seen": {}}


async def test_lists_are_shared(
    operator: Enea, service: Service, freezer: FrozenDateTimeFactory
) -> None:
    await operator.watch(CHUSANY_5, {"district": 12}).async_update()
    await operator.watch(CHUSANY_5, {"district": 12}).async_update()
    assert service.outages.await_count == 2
    freezer.tick(timedelta(minutes=5))
    await operator.watch(CHUSANY_5, {"district": 12}).async_update()
    assert service.outages.await_count == 4


async def test_serves(operator: Enea, service: Service) -> None:
    assert await operator.async_serves(CHUSANY_5) is True
    assert await operator.async_serves(replace(CHUSANY_5, city="Kępa")) is None


async def test_check(operator: Enea) -> None:
    with patch.object(EneaClient, "async_check", autospec=True) as check:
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
        "operator": "enea",
        "city": "Pino Guowo",
        "city_id": "9000625",
        "commune_id": "903405",
        "commune": "Stemin",
        "street": "Chusany",
        "street_id": "90452",
        "house_number": "5",
    }
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Pino Guowo, Chusany 5",
        data=data,
        options=dict(DEFAULT_OPTIONS),
    )
    await setup_entry(hass, entry)

    outage = get_state(hass, "binary_sensor.pino_guowo_chusany_5_power_outage")
    assert outage.state == "on"
    assert outage.attributes["outage_id"] == PLANNED
    assert (
        get_state(hass, "binary_sensor.pino_guowo_chusany_5_power_failure").state
        == "on"
    )
    assert (
        get_state(hass, "binary_sensor.pino_guowo_chusany_5_planned_outage").state
        == "on"
    )
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.entry_id), entry.entry_id
    )
    assert device is not None
    assert (device.manufacturer, device.model) == ("Enea Operator", "Opalenica")


async def test_search_without_a_district(operator: Enea, service: Service) -> None:
    """A place found only without a district is looked for in the failures."""

    async def search(
        _client: EneaClient, term: str, district: int | None = None
    ) -> list[str]:
        return [LABEL] if district is None else []

    service.search.side_effect = search
    watch = operator.watch(CHUSANY_5, {})
    await watch.async_update()
    assert watch.state["district"] == 12
