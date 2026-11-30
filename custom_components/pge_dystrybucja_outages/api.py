"""Client for the public PGE Dystrybucja outage feed.

The feed is the JSON API behind pgedystrybucja.pl/wylaczenia. It is not
documented; the HTML pages of the same site sit behind a bot-protection
challenge, so an HTML answer from the API is reported as being blocked.
"""

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from http import HTTPStatus
import json
import logging
from typing import Any, Final

from aiohttp import ClientError, ClientSession

from .const import FEED_URL, PGE_TIMEZONE
from .models import InvalidOutageError, Outage

_LOGGER = logging.getLogger(__name__)

DEFAULT_TIMEOUT: Final = 30.0
# No region has this id, so the feed answers with an empty list: the
# cheapest request that proves the feed is reachable and serves JSON.
PROBE_REGION: Final = "999"
DEFAULT_USER_AGENT: Final = "HomeAssistant-PGE-Dystrybucja"

_REFUSED: Final = frozenset(
    {HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN, HTTPStatus.TOO_MANY_REQUESTS}
)


class PgeDystrybucjaError(Exception):
    """Base class for errors talking to the outage feed."""


class PgeDystrybucjaConnectionError(PgeDystrybucjaError):
    """The feed could not be reached."""


class PgeDystrybucjaBlockedError(PgeDystrybucjaError):
    """The request was refused, most likely by bot protection."""


class PgeDystrybucjaResponseError(PgeDystrybucjaError):
    """The feed answered with something other than the expected list."""


@dataclass(frozen=True, slots=True)
class OutageFeed:
    """One download of the feed."""

    outages: tuple[Outage, ...]
    skipped: int
    """Entries that could not be interpreted and were left out."""

    fetched_at: datetime


class PgeDystrybucjaClient:
    """Fetch outages from the PGE Dystrybucja feed."""

    def __init__(
        self,
        session: ClientSession,
        *,
        url: str = FEED_URL,
        user_agent: str = DEFAULT_USER_AGENT,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        """Initialize the client with a shared aiohttp session."""
        self._session = session
        self._url = url
        self._headers = {"User-Agent": user_agent, "Accept": "application/json"}
        self._timeout = timeout

    async def async_get_outages(self, region_id: str | None = None) -> OutageFeed:
        """Fetch all outages, or those of one distribution region."""
        params = {"regionIdentifier": region_id} if region_id else None
        payload = await self._async_get_json(params)
        if not isinstance(payload, list):
            raise PgeDystrybucjaResponseError(
                f"expected a list of outages, got {type(payload).__name__}"
            )

        outages: list[Outage] = []
        skipped = 0
        for entry in payload:
            try:
                outages.append(parse_entry(entry))
            except InvalidOutageError as err:
                skipped += 1
                _LOGGER.debug("Skipping outage entry: %s", err)
        if skipped:
            _LOGGER.debug("Skipped %d of %d outage entries", skipped, len(payload))
        return OutageFeed(tuple(outages), skipped, datetime.now(PGE_TIMEZONE))

    async def async_check(self) -> None:
        """Raise if the feed cannot be reached or does not answer with a list."""
        payload = await self._async_get_json({"regionIdentifier": PROBE_REGION})
        if not isinstance(payload, list):
            raise PgeDystrybucjaResponseError(
                f"expected a list of outages, got {type(payload).__name__}"
            )

    async def _async_get_json(self, params: Mapping[str, str] | None) -> Any:  # noqa: ANN401
        try:
            async with (
                asyncio.timeout(self._timeout),
                self._session.get(
                    self._url, params=params, headers=self._headers
                ) as response,
            ):
                status = response.status
                content_type = response.content_type
                body = await response.read() if status < HTTPStatus.BAD_REQUEST else b""
        except TimeoutError as err:
            raise PgeDystrybucjaConnectionError("the feed did not answer") from err
        except ClientError as err:
            raise PgeDystrybucjaConnectionError(str(err) or repr(err)) from err

        if status in _REFUSED:
            raise PgeDystrybucjaBlockedError(
                f"the feed refused the request (HTTP {status})"
            )
        if status >= HTTPStatus.BAD_REQUEST:
            raise PgeDystrybucjaConnectionError(f"the feed answered HTTP {status}")
        if content_type == "text/html":
            raise PgeDystrybucjaBlockedError(
                "the feed answered with an HTML page (bot protection?)"
            )
        try:
            return json.loads(body)
        except ValueError as err:
            raise PgeDystrybucjaResponseError("the feed returned invalid JSON") from err


def parse_entry(entry: object) -> Outage:
    """Read one entry of the feed, or raise InvalidOutageError."""
    if not isinstance(entry, Mapping):
        raise InvalidOutageError(f"expected an object, got {entry!r}")
    try:
        return Outage.from_api(entry)
    except InvalidOutageError:
        raise
    except (AttributeError, KeyError, TypeError, ValueError, ArithmeticError) as err:
        # A change in the feed's format must cost one entry, not the update.
        raise InvalidOutageError(f"malformed entry: {err!r}") from err
