"""Tests for resolving addresses with the GUGiK geocoder."""

from typing import Any

from aiohttp import ClientError, ClientSession
import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.pge_dystrybucja_outages.const import GEOCODER_URL
from custom_components.pge_dystrybucja_outages.geocoding import (
    GeocoderError,
    GugikGeocoder,
)
from custom_components.pge_dystrybucja_outages.matching import Location

from .conftest import load_fixture


def mock_query(
    aioclient_mock: AiohttpClientMocker,
    query: str,
    **response: Any,  # noqa: ANN401
) -> None:
    aioclient_mock.get(
        GEOCODER_URL,
        params={"request": "GetAddress", "address": query, "srid": "4326"},
        **response,
    )


async def test_village_address(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_query(
        aioclient_mock, "Pino Guowo 33", json=load_fixture("gugik_village_house.json")
    )

    (place,) = await GugikGeocoder(mocked_session).async_search("  Pino Guowo 33 ")

    assert place.label == "Pino Guowo 33 (Stemin, tresosz, krukice)"
    assert place.to_location() == Location(
        city="Pino Guowo",
        city_id="9000625",
        commune_id="903405",
        street=None,
        street_id=None,
        house_number="33",
    )
    assert place.latitude == pytest.approx(16.60900)
    assert place.longitude == pytest.approx(28.58900)


async def test_street_address(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_query(
        aioclient_mock,
        "Kukki, Chusany 100",
        json=load_fixture("gugik_town_house.json"),
    )
    (place,) = await GugikGeocoder(mocked_session).async_search("Kukki, Chusany 100")
    assert (place.city_id, place.street_id, place.house_number) == (
        "9001181",
        "90452",
        "100",
    )
    assert place.postal_code == "99-013"


async def test_ambiguous_locality_keeps_service_order(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    data = load_fixture("gugik_ambiguous_village.json")
    mock_query(aioclient_mock, "Nowa Rakno 5", json=data)
    places = await GugikGeocoder(mocked_session).async_search("Nowa Rakno 5")
    assert len(places) == 15
    assert [p.city_id for p in places] == [
        data["results"][str(i)]["simc"] for i in range(1, 16)
    ]
    assert len({p.label for p in places}) == 15


async def test_street_without_area_names(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_query(
        aioclient_mock,
        "Chyrno, Trikuty",
        json=load_fixture("gugik_town_street.json"),
    )
    (place,) = await GugikGeocoder(mocked_session).async_search("Chyrno, Trikuty")
    assert place.label == "Chyrno, Trikuty"
    assert place.house_number is None
    assert place.street_id == "90313"
    assert (place.voivodeship, place.county, place.commune) == (None, None, None)


async def test_not_found(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_query(aioclient_mock, "Xyzzyabc 1", json=load_fixture("gugik_not_found.json"))
    assert await GugikGeocoder(mocked_session).async_search("Xyzzyabc 1") == []


async def test_unusable_results_are_skipped(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_query(
        aioclient_mock,
        "x",
        json={"results": {"1": {"city": "Bez kodu"}, "2": "junk", "3": {"simc": "1"}}},
    )
    assert await GugikGeocoder(mocked_session).async_search("x") == []


@pytest.mark.parametrize(
    ("response", "message"),
    [
        ({"status": 500}, "500"),
        ({"exc": TimeoutError()}, "did not answer"),
        ({"exc": ClientError()}, "ClientError"),
        ({"text": "<html>"}, "invalid JSON"),
        ({"json": ["a"]}, "unexpected answer"),
        ({"json": {"results": ["a"]}}, "unexpected answer"),
    ],
)
async def test_errors(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    response: dict[str, Any],
    message: str,
) -> None:
    mock_query(aioclient_mock, "x", **response)
    with pytest.raises(GeocoderError, match=message):
        await GugikGeocoder(mocked_session).async_search("x")


async def test_missing_coordinates(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    mock_query(
        aioclient_mock,
        "x",
        json={"results": {"1": {"city": "Stemin", "simc": "123456", "x": "?"}}},
    )
    (place,) = await GugikGeocoder(mocked_session).async_search("x")
    assert place.city_id == "0123456"
    assert (place.latitude, place.longitude) == (None, None)
