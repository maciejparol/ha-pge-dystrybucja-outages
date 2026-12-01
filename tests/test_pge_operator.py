"""Tests for PGE Dystrybucja as an operator."""

from unittest.mock import AsyncMock, patch

from aiohttp import ClientSession
import pytest

from custom_components.poland_power_outages.matching import Location
from custom_components.poland_power_outages.operators.pge.api import (
    PgeDystrybucjaClient,
)
from custom_components.poland_power_outages.operators.pge.districts import DISTRICTS
from custom_components.poland_power_outages.operators.pge.operator import (
    PgeDystrybucja,
)


@pytest.fixture
def operator() -> PgeDystrybucja:
    return PgeDystrybucja(AsyncMock(spec=ClientSession), "Test/1.0")


@pytest.mark.parametrize(
    ("found", "serves"), [({"9000625", "9000626"}, True), ({"9000626"}, False)]
)
async def test_serves(
    operator: PgeDystrybucja, found: set[str], *, serves: bool
) -> None:
    location = Location(city="Pino Guowo", city_id="9000625", house_number="33")
    with patch.object(
        PgeDystrybucjaClient, "async_find_localities", autospec=True, return_value=found
    ) as find:
        assert await operator.async_serves(location) is serves
    assert find.call_args.args[1] == "Pino Guowo"


async def test_serves_a_district_as_its_city(operator: PgeDystrybucja) -> None:
    district = DISTRICTS[0]
    location = Location(city=district.name, city_id=district.city_id)
    with patch.object(
        PgeDystrybucjaClient,
        "async_find_localities",
        autospec=True,
        return_value={district.parent_id},
    ) as find:
        assert await operator.async_serves(location) is True
    assert find.call_args.args[1] == district.city


async def test_serves_without_code(operator: PgeDystrybucja) -> None:
    location = Location(city="Pino Guowo", city_id=None)
    assert await operator.async_serves(location) is None
