"""Tests for the TAURON Dystrybucja service client."""

from datetime import datetime
from typing import Any

from aiohttp import ClientError, ClientSession
import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.poland_power_outages.const import TIMEZONE
from custom_components.poland_power_outages.operators.tauron.api import (
    TauronBlockedError,
    TauronClient,
    TauronConnectionError,
    TauronError,
    TauronNotFoundError,
    TauronResponseError,
)
from custom_components.poland_power_outages.operators.tauron.const import API_URL
from custom_components.poland_power_outages.operators.tauron.models import (
    TauronCity,
    TauronStreet,
)

from .conftest import load_fixture

JSON = {"content-type": "application/json; charset=utf-8"}
PROBLEM = {"content-type": "application/problem+json; charset=utf-8"}
CITY_URL = f"{API_URL}enum/geo/city"
STREET_URL = f"{API_URL}enum/geo/street"
ADDRESS_URL = f"{API_URL}outages/address"
COMMUNE_URL = f"{API_URL}outages/area"

START = datetime(2026, 11, 30, 22, 0, tzinfo=TIMEZONE)
END = datetime(2026, 12, 14, 22, 0, tzinfo=TIMEZONE)
PERIOD = {"fromDate": "2026-11-30T21:00:00.000Z", "toDate": "2026-12-14T21:00:00.000Z"}


@pytest.fixture
def city() -> TauronCity:
    return TauronCity.from_api(load_fixture("tauron/city.json"))


@pytest.fixture
def street() -> TauronStreet:
    return TauronStreet.from_api(load_fixture("tauron/street.json"))


async def test_get_city(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    params = {"cityName": "Wyrzyki Dolne", "citySIMC": "9000731"}
    aioclient_mock.get(
        CITY_URL, params=params, json=load_fixture("tauron/city.json"), headers=JSON
    )
    client = TauronClient(mocked_session, user_agent="Test/1.0")

    city = await client.async_get_city("Wyrzyki Dolne", "9000731")

    assert city.gaid == 90731
    (_, url, _, headers) = aioclient_mock.mock_calls[0]
    assert url.query == params
    assert headers["User-Agent"] == "Test/1.0"


async def test_get_street(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    city: TauronCity,
) -> None:
    params = {"streetName": "Jana Kruczka", "ownerGAID": "90731", "streetULIC": "90417"}
    aioclient_mock.get(
        STREET_URL, params=params, json=load_fixture("tauron/street.json"), headers=JSON
    )
    street = await TauronClient(mocked_session).async_get_street(
        city, "Jana Kruczka", "90417"
    )
    assert street.gaid == 904170


async def test_get_address_outages(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    city: TauronCity,
    street: TauronStreet,
) -> None:
    params = {"cityGAID": "90731", "streetGAID": "904170", "houseNo": "2", **PERIOD}
    aioclient_mock.get(
        ADDRESS_URL,
        params=params,
        json=load_fixture("tauron/address_outages.json"),
        headers=JSON,
    )
    answer = await TauronClient(mocked_session).async_get_address_outages(
        city, street, "2", start=START, end=END
    )
    assert answer.address_point_id == 7001234
    assert len(answer.outages) == 4
    assert answer.fetched_at.tzinfo is TIMEZONE


async def test_get_commune_outages(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    city: TauronCity,
) -> None:
    params = {
        "provinceGAID": "90",
        "districtGAID": "901",
        "communeGAID": "9017",
        **PERIOD,
    }
    aioclient_mock.get(
        COMMUNE_URL,
        params=params,
        json=load_fixture("tauron/commune_outages.json"),
        headers=JSON,
    )
    answer = await TauronClient(mocked_session).async_get_commune_outages(
        city, start=START, end=END
    )
    assert answer.in_service_area
    assert len(answer.outages) == 1


async def test_check(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.get(
        CITY_URL,
        params={"cityName": "Probe", "citySIMC": "0000000"},
        status=404,
        headers=PROBLEM,
    )
    await TauronClient(mocked_session).async_check()


async def test_check_blocked(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.get(CITY_URL, status=403)
    with pytest.raises(TauronBlockedError):
        await TauronClient(mocked_session).async_check()


async def test_unknown_code(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.get(
        CITY_URL,
        status=404,
        json={"status": 404, "detail": "Brak pozycji dla przekazanego citySIMC"},
        headers=PROBLEM,
    )
    with pytest.raises(TauronNotFoundError, match="enum/geo/city") as raised:
        await TauronClient(mocked_session).async_get_city("Wyrzyki Dolne", "0000001")
    assert "Wyrzyki" not in str(raised.value)


@pytest.mark.parametrize(
    ("response", "error", "message"),
    [
        ({"status": 403}, TauronBlockedError, "HTTP 403"),
        ({"status": 429}, TauronBlockedError, "HTTP 429"),
        ({"status": 400, "headers": PROBLEM}, TauronResponseError, "rejected"),
        ({"status": 503}, TauronConnectionError, "HTTP 503"),
        (
            {"text": "<html>captcha</html>", "headers": {"content-type": "text/html"}},
            TauronBlockedError,
            "HTML",
        ),
        ({"text": "{oops", "headers": JSON}, TauronResponseError, "invalid JSON"),
        ({"json": [], "headers": JSON}, TauronResponseError, "list"),
        ({"json": {"GAID": 1}, "headers": JSON}, TauronResponseError, "unexpected"),
        ({"exc": TimeoutError()}, TauronConnectionError, "did not answer"),
        ({"exc": ClientError("reset")}, TauronConnectionError, "reset"),
        ({"exc": ClientError()}, TauronConnectionError, "ClientError"),
    ],
)
async def test_errors(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    response: dict[str, Any],
    error: type[TauronError],
    message: str,
) -> None:
    aioclient_mock.get(CITY_URL, **response)
    with pytest.raises(error, match=message):
        await TauronClient(mocked_session).async_get_city("Wyrzyki Dolne", "9000731")


async def test_malformed_outage_list(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    city: TauronCity,
) -> None:
    aioclient_mock.get(COMMUNE_URL, json={"OutageItems": "none"}, headers=JSON)
    with pytest.raises(TauronResponseError, match="unexpected"):
        await TauronClient(mocked_session).async_get_commune_outages(
            city, start=START, end=END
        )
