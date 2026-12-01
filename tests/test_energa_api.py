"""Tests for the client of Energa Operator's outage list."""

from typing import Any

from aiohttp import ClientError, ClientSession
import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.poland_power_outages.operators import OperatorBlockedError
from custom_components.poland_power_outages.operators.energa.api import (
    EnergaClient,
    EnergaConnectionError,
    EnergaResponseError,
)
from custom_components.poland_power_outages.operators.energa.const import (
    LIST_URL,
    OUTAGES_PAGE_URL,
)

from .conftest import FIXTURES, load_fixture

VERSION = "https://energa-operator.pl/__system/api/document/EXTERNAL_DOCUMENT-305647/1796118178"


async def test_version_from_the_page(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.get(
        OUTAGES_PAGE_URL, text=(FIXTURES / "energa/page.html").read_text("utf-8")
    )
    assert await EnergaClient(mocked_session).async_get_version() == VERSION


async def test_page_without_a_version(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.get(OUTAGES_PAGE_URL, text="<html></html>")
    assert await EnergaClient(mocked_session).async_get_version() is None


async def test_check(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.get(OUTAGES_PAGE_URL, text="<html></html>")
    await EnergaClient(mocked_session).async_check()


@pytest.mark.parametrize("version", [VERSION, None])
async def test_feed(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    version: str | None,
) -> None:
    aioclient_mock.get(version or LIST_URL, json=load_fixture("energa/list.json"))
    feed = await EnergaClient(mocked_session, user_agent="Test/1.0").async_get_feed(
        version
    )
    assert len(feed.outages) == 4
    assert feed.version == version
    assert aioclient_mock.mock_calls[0][3]["User-Agent"] == "Test/1.0"


@pytest.mark.parametrize(
    ("response", "error", "message"),
    [
        ({"status": 403}, OperatorBlockedError, "refused"),
        ({"status": 500}, EnergaConnectionError, "HTTP 500"),
        ({"exc": TimeoutError()}, EnergaConnectionError, "did not answer"),
        ({"exc": ClientError()}, EnergaConnectionError, "ClientError"),
        ({"text": "<html>"}, EnergaResponseError, "invalid JSON"),
        ({"json": {"document": {}}}, EnergaResponseError, "no list"),
    ],
)
async def test_errors(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    response: dict[str, Any],
    error: type[Exception],
    message: str,
) -> None:
    aioclient_mock.get(LIST_URL, **response)
    with pytest.raises(error, match=message):
        await EnergaClient(mocked_session).async_get_feed(None)
