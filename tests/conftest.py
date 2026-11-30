"""Shared fixtures."""

import asyncio
from collections.abc import AsyncIterator
import gzip
import json
from pathlib import Path
from typing import Any

from aiohttp import ClientSession
import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.pge_dystrybucja.models import Outage

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> Any:  # noqa: ANN401
    """Load a JSON fixture, transparently decompressing ``.gz`` files."""
    path = FIXTURES / name
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            return json.load(handle)
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def full_feed() -> list[dict[str, Any]]:
    """Return a complete download of the feed (2026-11-30, 895 entries)."""
    data: list[dict[str, Any]] = load_fixture("power_outage_2026-11-30.json.gz")
    return data


@pytest.fixture(scope="session")
def full_feed_outages(full_feed: list[dict[str, Any]]) -> list[Outage]:
    """Return the complete feed parsed into outages."""
    return [Outage.from_api(entry) for entry in full_feed]


@pytest.fixture
def region_feed() -> list[dict[str, Any]]:
    """Return the feed of one region (Trynina Steno, id 21)."""
    data: list[dict[str, Any]] = load_fixture("power_outage_region_21.json")
    return data


@pytest.fixture
async def mocked_session(
    aioclient_mock: AiohttpClientMocker,
) -> AsyncIterator[ClientSession]:
    """Return an aiohttp session whose requests are answered by the mocker."""
    session = aioclient_mock.create_session(asyncio.get_running_loop())
    yield session
    await session.close()
