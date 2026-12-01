"""Tests for finding the plot under an address."""

from typing import Any

from aiohttp import ClientError, ClientSession
import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.poland_power_outages.const import PLOT_SERVICE_URL
from custom_components.poland_power_outages.plots import (
    FoundPlot,
    Plot,
    PlotFinder,
    PlotFinderError,
    plot_query,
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


SEARCH_FIELDS = "id,voivodeship,county,commune,region,parcel,geom_extent"


def mock_search(aioclient_mock: AiohttpClientMocker, query: str, text: str) -> None:
    aioclient_mock.get(
        PLOT_SERVICE_URL,
        params={
            "request": "GetParcelByIdOrNr",
            "id": query,
            "result": SEARCH_FIELDS,
            "srid": "4326",
        },
        text=text,
    )


@pytest.mark.parametrize(
    ("text", "query"),
    [
        ("Stemin, dz. 24/35", "Stemin 24/35"),
        ("dz. 24 / 35 Stemin", "Stemin 24/35"),
        ("Stemin działka nr 7", "Stemin 7"),
        ("  Pino  Guowo,  dz.83 ", "Pino Guowo 83"),
        ("904500_2.0001.24/35", "904500_2.0001.24/35"),
        ("904500_8.0108.AR_12.24/35", "904500_8.0108.AR_12.24/35"),
        ("dz. 24/35", None),
        ("Kukki, Działkowa 5", None),
        ("Kukki, Chusany 100", None),
    ],
)
def test_plot_query(text: str, query: str | None) -> None:
    assert plot_query(text) == query


async def test_search(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_search(
        aioclient_mock,
        "Stemin 24/35",
        "4\n"
        "903405_2.0001.24/35|krukice|powiat tresosz|Stemin|Stemin|24/35|"
        "22.0,10.5,22.5,11.0\n"
        "904500_2.0003.24/35|krukice|powiat Kukki|Kukki|Stemin|24/35|x,y\n"
        "|krukice|powiat Kukki|Kukki|Stemin|24/35|22.0,10.5,22.5,11.0\n"
        "too|few\n",
    )
    (found,) = await PlotFinder(mocked_session).async_search("Stemin 24/35")
    assert found == FoundPlot(
        plot=Plot("903405_2.0001.24/35", "24/35"),
        precinct="Stemin",
        commune="Stemin",
        county="tresosz",
        voivodeship="krukice",
        latitude=10.75,
        longitude=22.25,
    )
    assert found.commune_id == "903405"


async def test_search_finds_nothing(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_search(aioclient_mock, "Stemin 999", NOT_FOUND)
    assert await PlotFinder(mocked_session).async_search("Stemin 999") == []


async def test_search_unexpected_answer(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_search(aioclient_mock, "Stemin 1", "<html>")
    with pytest.raises(PlotFinderError, match="unexpected answer"):
        await PlotFinder(mocked_session).async_search("Stemin 1")
