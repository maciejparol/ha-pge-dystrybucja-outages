"""Shared fixtures."""

import asyncio
from collections.abc import AsyncIterator, Iterator
import gzip
import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, patch

from aiohttp import ClientSession
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, State
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.poland_power_outages.const import DEFAULT_OPTIONS, DOMAIN
from custom_components.poland_power_outages.models import Outage
from custom_components.poland_power_outages.operators.pge.api import (
    OutageFeed,
    PgeDystrybucjaClient,
)
from custom_components.poland_power_outages.operators.pge.feed import parse_outage
from custom_components.poland_power_outages.plots import PlotFinder, PlotFinderError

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
    data: list[dict[str, Any]] = load_fixture("pge/power_outage_2026-11-30.json.gz")
    return data


@pytest.fixture(scope="session")
def full_feed_outages(full_feed: list[dict[str, Any]]) -> list[Outage]:
    """Return the complete feed parsed into outages."""
    return [parse_outage(entry) for entry in full_feed]


@pytest.fixture
def region_feed() -> list[dict[str, Any]]:
    """Return the feed of one region (Trynina Steno, id 21)."""
    data: list[dict[str, Any]] = load_fixture("pge/power_outage_region_21.json")
    return data


@pytest.fixture
async def mocked_session(
    aioclient_mock: AiohttpClientMocker,
) -> AsyncIterator[ClientSession]:
    """Return an aiohttp session whose requests are answered by the mocker."""
    session = aioclient_mock.create_session(asyncio.get_running_loop())
    yield session
    await session.close()


@pytest.fixture(autouse=True)
def plot_finder() -> Iterator[AsyncMock]:
    """Answer plot lookups as if the service were down; tests may change it."""
    with patch.object(
        PlotFinder,
        "async_find",
        autospec=True,
        side_effect=PlotFinderError("offline"),
    ) as mock:
        yield mock


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Load the integration from custom_components in every test."""


PINO_GUOWO_33 = {
    "operator": "pge",
    "city": "Pino Guowo",
    "city_id": "9000625",
    "commune_id": "903405",
    "street": None,
    "street_id": None,
    "house_number": "33",
    "latitude": 16.60900,
    "longitude": 28.58900,
}

# 2026-11-30 08:30 in Warsaw: failure 641927 at Pino Guowo 33 is in progress
# (07:52:48-09:00), as in the recorded feed.
DURING_FAILURE = "2026-11-30T07:30:00+00:00"


@pytest.fixture
def feed_outages(full_feed_outages: list[Outage]) -> list[Outage]:
    """Return the outages the mocked feed serves; tests may change the list."""
    return list(full_feed_outages)


@pytest.fixture
def mock_client(feed_outages: list[Outage]) -> Iterator[AsyncMock]:
    """Serve ``feed_outages`` instead of the real feed."""

    async def get_outages(
        _client: PgeDystrybucjaClient, region_id: str | None = None
    ) -> OutageFeed:
        outages = [
            outage
            for outage in feed_outages
            if region_id is None or outage.region_id == region_id
        ]
        return OutageFeed(tuple(outages), 0, dt_util.now())

    with patch.object(
        PgeDystrybucjaClient,
        "async_get_outages",
        autospec=True,
        side_effect=get_outages,
    ) as mock:
        yield mock


@pytest.fixture
def config_entry() -> MockConfigEntry:
    """Return the entry of Pino Guowo 33, a village in region 21."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Pino Guowo 33",
        unique_id="9000625--33",
        data=dict(PINO_GUOWO_33),
        options=dict(DEFAULT_OPTIONS),
    )


async def setup_entry(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Add an entry and wait until it is set up."""
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


@pytest.fixture
async def warsaw(hass: HomeAssistant) -> None:
    """Run Home Assistant in Polish time, like the users of the integration."""
    await hass.config.async_set_time_zone("Europe/Warsaw")


@pytest.fixture
async def loaded_entry(
    hass: HomeAssistant,
    warsaw: None,
    freezer: FrozenDateTimeFactory,
    mock_client: AsyncMock,
    config_entry: MockConfigEntry,
) -> MockConfigEntry:
    """Set up Pino Guowo 33 during its failure."""
    freezer.move_to(DURING_FAILURE)
    await setup_entry(hass, config_entry)
    return config_entry


def get_state(hass: HomeAssistant, entity_id: str) -> State:
    """Return the state of an entity that must exist."""
    state = hass.states.get(entity_id)
    assert state is not None, entity_id
    return state
