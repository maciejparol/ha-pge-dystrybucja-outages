"""Tests for the client of Stoen Operator's portal."""

from typing import Any

from aiohttp import ClientError, ClientSession
import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)

from custom_components.poland_power_outages.operators import OperatorBlockedError
from custom_components.poland_power_outages.operators.stoen import api
from custom_components.poland_power_outages.operators.stoen.api import (
    StoenClient,
    StoenConnectionError,
    StoenResponseError,
)
from custom_components.poland_power_outages.operators.stoen.const import (
    CONFIG_URL,
    EXTENSIVE_FAILURES_URL,
    FAILURES_URLS,
    PLANNED_URL,
)

from .conftest import load_fixture


def mock_failures(aioclient_mock: AiohttpClientMocker) -> None:
    lv, hv = FAILURES_URLS
    aioclient_mock.get(lv, json=load_fixture("stoen/failures_lv.json"))
    aioclient_mock.get(hv, json=load_fixture("stoen/failures_hv.json"))
    aioclient_mock.get(
        EXTENSIVE_FAILURES_URL, json=load_fixture("stoen/extensive.json")
    )


async def test_outages(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.post(PLANNED_URL, json=load_fixture("stoen/planned.json"))
    mock_failures(aioclient_mock)
    found = await StoenClient(mocked_session, user_agent="Test/1.0").async_get_outages()
    assert len(found.outages) == 5
    method, url, body, headers = aioclient_mock.mock_calls[0][:4]
    assert (method, str(url)) == ("post", PLANNED_URL)
    assert body["page"] == {"limit": 500, "offset": 0}
    assert headers["User-Agent"] == "Test/1.0"


async def test_planned_outages_page_by_page(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(api, "PAGE_SIZE", 2)
    planned = load_fixture("stoen/planned.json")
    pages = iter([planned[:2], planned[2:]])

    async def answer(method: str, url: Any, _data: Any) -> AiohttpClientMockResponse:  # noqa: ANN401
        return AiohttpClientMockResponse(method, url, json=next(pages))

    aioclient_mock.post(PLANNED_URL, side_effect=answer)
    mock_failures(aioclient_mock)
    found = await StoenClient(mocked_session).async_get_outages()
    offsets = [call[2]["page"]["offset"] for call in aioclient_mock.mock_calls[:2]]
    assert offsets == [0, 2]
    assert found.skipped == 2


async def test_check(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.get(CONFIG_URL, json=[{"key": "showMaintenance", "value": "false"}])
    await StoenClient(mocked_session).async_check()


@pytest.mark.parametrize(
    ("planned", "message"),
    [({"json": {"x": 1}}, "planned outages"), ({"text": "<html>"}, "invalid JSON")],
)
async def test_unexpected_answers(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    planned: dict[str, Any],
    message: str,
) -> None:
    aioclient_mock.post(PLANNED_URL, **planned)
    with pytest.raises(StoenResponseError, match=message):
        await StoenClient(mocked_session).async_get_outages()


async def test_unexpected_failures(
    aioclient_mock: AiohttpClientMocker, mocked_session: ClientSession
) -> None:
    aioclient_mock.post(PLANNED_URL, json=[])
    aioclient_mock.get(FAILURES_URLS[0], json={"items": None})
    with pytest.raises(StoenResponseError, match="failures"):
        await StoenClient(mocked_session).async_get_outages()


@pytest.mark.parametrize(
    ("response", "error", "message"),
    [
        ({"status": 403}, OperatorBlockedError, "refused"),
        ({"status": 500}, StoenConnectionError, "HTTP 500"),
        ({"exc": TimeoutError()}, StoenConnectionError, "did not answer"),
        ({"exc": ClientError()}, StoenConnectionError, "ClientError"),
    ],
)
async def test_errors(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    response: dict[str, Any],
    error: type[Exception],
    message: str,
) -> None:
    aioclient_mock.get(CONFIG_URL, **response)
    with pytest.raises(error, match=message):
        await StoenClient(mocked_session).async_check()


async def test_planned_outages_stop_after_the_last_page(
    aioclient_mock: AiohttpClientMocker,
    mocked_session: ClientSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A list that never ends is read up to a limit."""
    monkeypatch.setattr(api, "PAGE_SIZE", 1)
    monkeypatch.setattr(api, "_MAX_PAGES", 2)
    aioclient_mock.post(PLANNED_URL, json=load_fixture("stoen/planned.json")[:1])
    mock_failures(aioclient_mock)
    await StoenClient(mocked_session).async_get_outages()
    assert [call[0] for call in aioclient_mock.mock_calls[:3]] == [
        "post",
        "post",
        "get",
    ]
