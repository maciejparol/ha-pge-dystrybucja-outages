"""Tests for finding the plot under an address."""

from typing import Any

from aiohttp import ClientError, ClientSession
import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.poland_power_outages.const import PLOT_SERVICE_URL
from custom_components.poland_power_outages.plots import (
    Plot,
    PlotFinder,
    PlotFinderError,
)

NOT_FOUND = "-1 brak wyników\nbłędny format odpowiedzi XML, usługa zwróciła odpowiedź"


@pytest.fixture
def plot_finder() -> None:
    """Use the real finder here, against the mocked service."""


def mock_point(aioclient_mock: AiohttpClientMocker, **response: Any) -> None:  # noqa: ANN401
    aioclient_mock.get(
        PLOT_SERVICE_URL,
        params={
            "request": "GetParcelByXY",
            "xy": "28.589,16.609,4326",
            "result": "id,parcel",
        },
        **response,
    )


async def test_found(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_point(aioclient_mock, text="0\n903405_2.0001.24/35|24/35\n")
    plot = await PlotFinder(mocked_session).async_find(16.609, 28.589)
    assert plot == Plot("903405_2.0001.24/35", "24/35")


async def test_not_found(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_point(aioclient_mock, text=NOT_FOUND)
    assert await PlotFinder(mocked_session).async_find(16.609, 28.589) is None


@pytest.mark.parametrize(
    ("response", "message"),
    [
        ({"status": 500}, "500"),
        ({"exc": TimeoutError()}, "did not answer"),
        ({"exc": ClientError()}, "ClientError"),
        ({"text": "-1 błędny format współrzędnych"}, "unexpected answer"),
        ({"text": "0\n"}, "unexpected answer"),
        ({"text": "0\n|24/35"}, "unexpected answer"),
        ({"text": ""}, "unexpected answer"),
        ({"text": "<html>"}, "unexpected answer"),
    ],
)
async def test_errors(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    response: dict[str, Any],
    message: str,
) -> None:
    mock_point(aioclient_mock, **response)
    with pytest.raises(PlotFinderError, match=message):
        await PlotFinder(mocked_session).async_find(16.609, 28.589)
