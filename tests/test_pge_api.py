"""Tests for the outage feed client."""

from typing import Any

from aiohttp import ClientError, ClientSession
import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.poland_power_outages.const import TIMEZONE
from custom_components.poland_power_outages.operators.pge.api import (
    PROBE_REGION,
    PgeDystrybucjaBlockedError,
    PgeDystrybucjaClient,
    PgeDystrybucjaConnectionError,
    PgeDystrybucjaError,
    PgeDystrybucjaResponseError,
)
from custom_components.poland_power_outages.operators.pge.const import (
    FEED_URL,
    LOCALITY_SEARCH_URL,
)

JSON = {"content-type": "application/json"}


async def test_region_feed(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    region_feed: list[dict[str, Any]],
) -> None:
    aioclient_mock.get(
        FEED_URL, params={"regionIdentifier": "21"}, json=region_feed, headers=JSON
    )
    client = PgeDystrybucjaClient(mocked_session, user_agent="Test/1.0")

    feed = await client.async_get_outages("21")

    assert len(feed.outages) == len(region_feed) == 26
    assert feed.skipped == 0
    assert {outage.region_id for outage in feed.outages} == {"21"}
    assert feed.fetched_at.tzinfo is TIMEZONE
    (_, url, _, headers) = aioclient_mock.mock_calls[0]
    assert url.query == {"regionIdentifier": "21"}
    assert headers["User-Agent"] == "Test/1.0"


async def test_whole_feed_without_region(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    region_feed: list[dict[str, Any]],
) -> None:
    aioclient_mock.get(FEED_URL, json=region_feed[:2], headers=JSON)
    feed = await PgeDystrybucjaClient(mocked_session).async_get_outages()
    assert len(feed.outages) == 2
    assert not aioclient_mock.mock_calls[0][1].query


async def test_uninterpretable_entries_are_skipped(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    region_feed: list[dict[str, Any]],
) -> None:
    aioclient_mock.get(
        FEED_URL, json=[region_feed[0], {"id": "x"}, "junk", {}], headers=JSON
    )
    feed = await PgeDystrybucjaClient(mocked_session).async_get_outages()
    assert [outage.id for outage in feed.outages] == [str(region_feed[0]["id"])]
    assert feed.skipped == 3


@pytest.mark.parametrize(
    "change",
    [
        {"dateRanges": [None]},
        {"dateRanges": 5},
        {"addresses": [None]},
        {"addresses": [{"teryt": "Pino Guowo"}]},
    ],
)
async def test_malformed_entries_are_skipped(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    region_feed: list[dict[str, Any]],
    change: dict[str, Any],
) -> None:
    """Found by tests/fuzz/feed_entry.py: one bad entry must not fail the update."""
    aioclient_mock.get(
        FEED_URL, json=[{**region_feed[0], **change}, region_feed[1]], headers=JSON
    )
    feed = await PgeDystrybucjaClient(mocked_session).async_get_outages()
    assert [outage.id for outage in feed.outages] == [str(region_feed[1]["id"])]
    assert feed.skipped == 1


@pytest.mark.parametrize(
    ("response", "error", "message"),
    [
        ({"status": 403}, PgeDystrybucjaBlockedError, "HTTP 403"),
        ({"status": 429}, PgeDystrybucjaBlockedError, "HTTP 429"),
        ({"status": 503}, PgeDystrybucjaConnectionError, "HTTP 503"),
        (
            {"text": "<html>captcha</html>", "headers": {"content-type": "text/html"}},
            PgeDystrybucjaBlockedError,
            "HTML",
        ),
        ({"text": "{oops", "headers": JSON}, PgeDystrybucjaResponseError, "JSON"),
        ({"json": {"a": 1}, "headers": JSON}, PgeDystrybucjaResponseError, "dict"),
        ({"exc": TimeoutError()}, PgeDystrybucjaConnectionError, "did not answer"),
        ({"exc": ClientError("reset")}, PgeDystrybucjaConnectionError, "reset"),
        ({"exc": ClientError()}, PgeDystrybucjaConnectionError, "ClientError"),
    ],
)
async def test_errors(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    response: dict[str, Any],
    error: type[PgeDystrybucjaError],
    message: str,
) -> None:
    aioclient_mock.get(FEED_URL, **response)
    with pytest.raises(error, match=message):
        await PgeDystrybucjaClient(mocked_session).async_get_outages()


async def test_check(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.get(
        FEED_URL, params={"regionIdentifier": PROBE_REGION}, json=[], headers=JSON
    )
    await PgeDystrybucjaClient(mocked_session).async_check()
    assert aioclient_mock.mock_calls[0][1].query == {"regionIdentifier": "999"}


async def test_check_rejects_unexpected_answers(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.get(
        FEED_URL, params={"regionIdentifier": PROBE_REGION}, json={}, headers=JSON
    )
    with pytest.raises(PgeDystrybucjaResponseError, match="dict"):
        await PgeDystrybucjaClient(mocked_session).async_check()


async def test_find_localities(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.get(
        LOCALITY_SEARCH_URL,
        params={"cityName": "Pino Guowo", "scope": "PgeDystrybucja"},
        json=[
            {"cityName": "Pino Guowo", "citySym": "9000625", "communeCode": "903405"},
            {"cityName": "Pino Guowo", "citySym": 900626},
            {"cityName": "Bez kodu", "citySym": None},
            "junk",
        ],
        headers=JSON,
    )
    found = await PgeDystrybucjaClient(mocked_session).async_find_localities(
        "Pino Guowo"
    )
    assert found == {"9000625", "0900626"}


async def test_find_localities_rejects_unexpected_answers(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.get(LOCALITY_SEARCH_URL, json={"a": 1}, headers=JSON)
    with pytest.raises(PgeDystrybucjaResponseError, match="dict"):
        await PgeDystrybucjaClient(mocked_session).async_find_localities("Pino Guowo")
