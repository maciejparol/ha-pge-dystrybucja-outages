"""Tests for the contract between the integration and its operators."""

from collections.abc import Mapping
from typing import Any
from unittest.mock import AsyncMock

from aiohttp import ClientSession

from custom_components.poland_power_outages.matching import Location
from custom_components.poland_power_outages.operators import Operator, Watch
from custom_components.poland_power_outages.operators.registry import OPERATORS


class Unsure(Operator):
    key = "unsure"
    name = "Unsure"
    outages_page = "https://example.com"

    async def async_check(self) -> None:
        return None

    def watch(self, location: Location, state: Mapping[str, Any]) -> Watch:
        raise NotImplementedError


async def test_an_operator_is_unsure_by_default() -> None:
    operator = Unsure(AsyncMock(spec=ClientSession), "Test/1.0")
    assert (
        await operator.async_serves(Location(city="Pino Guowo", city_id=None)) is None
    )


def test_registry_keys_match_operators() -> None:
    assert all(key == operator.key for key, operator in OPERATORS.items())
