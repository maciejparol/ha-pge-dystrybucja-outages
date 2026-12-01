"""Find the plot of land under an address, with GUGiK's ULDK service.

Operators sometimes name the plots (działki ewidencyjne) an outage affects
instead of house numbers. Knowing the plot under the address point lets such
an outage be matched. The plot is looked up once, from the coordinates the
geocoder gave.
"""

import asyncio
from dataclasses import dataclass
from typing import Final

from aiohttp import ClientError, ClientSession

from .const import PLOT_SERVICE_URL

DEFAULT_TIMEOUT: Final = 15.0
_FOUND: Final = "0"
_NOT_FOUND: Final = "brak wyników"


class PlotFinderError(Exception):
    """The plot service could not be reached or gave an unusable answer."""


@dataclass(frozen=True, slots=True)
class Plot:
    """A plot of land, as the land register identifies it."""

    identifier: str
    """The commune, precinct and number, e.g. ``"141207_5.0015.83"``."""

    number: str
    """The number within its precinct, e.g. ``"83"`` or ``"24/35"``."""


class PlotFinder:
    """Look up plots of land in GUGiK's ULDK service."""

    def __init__(
        self,
        session: ClientSession,
        *,
        url: str = PLOT_SERVICE_URL,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        """Initialize the finder with a shared aiohttp session."""
        self._session = session
        self._url = url
        self._timeout = timeout

    async def async_find(self, latitude: float, longitude: float) -> Plot | None:
        """Return the plot under a point, or ``None`` where there is none."""
        params = {
            "request": "GetParcelByXY",
            "xy": f"{longitude},{latitude},4326",
            "result": "id,parcel",
        }
        try:
            async with (
                asyncio.timeout(self._timeout),
                self._session.get(self._url, params=params) as response,
            ):
                response.raise_for_status()
                body = await response.read()
        except TimeoutError as err:
            raise PlotFinderError("the plot service did not answer") from err
        except ClientError as err:
            raise PlotFinderError(str(err) or repr(err)) from err
        return _read_answer(body.decode(errors="replace"))


def _read_answer(text: str) -> Plot | None:
    status, *rows = text.strip().splitlines() or [""]
    if status.startswith("-1") and _NOT_FOUND in status:
        return None
    identifier, _, number = rows[0].strip().partition("|") if rows else ("", "", "")
    if status.strip() != _FOUND or not identifier or not number:
        message = f"unexpected answer from the plot service: {status[:80]!r}"
        raise PlotFinderError(message)
    return Plot(identifier, number)
