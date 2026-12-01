"""Ask every service the integration reads whether it still answers as expected.

Run daily by the Live check workflow, which files an issue when a service
fails, and by hand with ``mise run live-check``. Each service is asked as
the integration asks it, through the integration's own clients, about
public offices or whole lists; the outages read must mostly be readable.

Usage: live_check.py [--report FILE]
"""

import argparse
import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
import sys
import time

from aiohttp import ClientSession, TCPConnector
from homeassistant.util.ssl import client_context

from custom_components.poland_power_outages.const import TIMEZONE, USER_AGENT
from custom_components.poland_power_outages.geocoding import GugikGeocoder
from custom_components.poland_power_outages.models import OutageKind
from custom_components.poland_power_outages.operators.enea.api import EneaClient
from custom_components.poland_power_outages.operators.energa.api import EnergaClient
from custom_components.poland_power_outages.operators.pge.api import (
    PgeDystrybucjaClient,
)
from custom_components.poland_power_outages.operators.stoen.api import StoenClient
from custom_components.poland_power_outages.operators.tauron.api import TauronClient
from custom_components.poland_power_outages.plots import PlotFinder

TIMEOUT = 120.0
ENEA_DISTRICT = 7
TAURON_CITY = ("Katowice", "0937474")
OFFICE = "Warszawa, Plac Bankowy 3/5"


class CheckFailedError(Exception):
    """A service answered, but not as expected."""


def _expect(condition: object, message: str) -> None:
    if not condition:
        raise CheckFailedError(message)


def _readable(read: int, skipped: int) -> str:
    _expect(read >= skipped, f"{skipped} of {read + skipped} outages unreadable")
    return f"{read} outages" + (f", {skipped} unreadable" if skipped else "")


async def check_pge(session: ClientSession) -> str:
    """Read PGE Dystrybucja's national feed."""
    feed = await PgeDystrybucjaClient(
        session, user_agent=USER_AGENT
    ).async_get_outages()
    _expect(feed.outages, "the national feed lists no outage")
    return _readable(len(feed.outages), feed.skipped)


async def check_tauron(session: ClientSession) -> str:
    """Find a city in TAURON's register and read its commune's outages."""
    client = TauronClient(session, user_agent=USER_AGENT)
    city = await client.async_get_city(*TAURON_CITY)
    now = datetime.now(TIMEZONE)
    found = await client.async_get_commune_outages(
        city, start=now - timedelta(days=1), end=now + timedelta(days=60)
    )
    _expect(found.in_service_area, f"{TAURON_CITY[0]} is outside TAURON's area")
    return f"{TAURON_CITY[0]}: " + _readable(len(found.outages), found.skipped)


async def check_energa(session: ClientSession) -> str:
    """Find the list's version on Energa's page and read the list."""
    client = EnergaClient(session, user_agent=USER_AGENT)
    version = await client.async_get_version()
    _expect(version, "the outages page names no version of the list")
    feed = await client.async_get_feed(version)
    _expect(feed.outages, "the list has no outage")
    return _readable(len(feed.outages), feed.skipped)


async def check_enea(session: ClientSession) -> str:
    """Read a district's planned outages and failures, and search."""
    client = EneaClient(session, user_agent=USER_AGENT)
    planned = await client.async_get_outages(ENEA_DISTRICT, OutageKind.PLANNED)
    failures = await client.async_get_outages(ENEA_DISTRICT, OutageKind.FAILURE)
    _expect(planned.outages, "the district lists no planned outage")
    _expect(
        all(outage.kind is OutageKind.PLANNED for outage in planned.outages),
        "the page of planned outages lists failures",
    )
    await client.async_search("Poznań")
    return (
        "planned "
        + _readable(len(planned.outages), planned.skipped)
        + (f"; failures {_readable(len(failures.outages), failures.skipped)}")
    )


async def check_stoen(session: ClientSession) -> str:
    """Read Stoen's planned outages and failures."""
    found = await StoenClient(session, user_agent=USER_AGENT).async_get_outages()
    return _readable(len(found.outages), found.skipped)


async def check_gugik(session: ClientSession) -> str:
    """Geocode a public office and find the plot under it."""
    found = await GugikGeocoder(session).async_find(OFFICE)
    place = next((place for place in found if place.exact), None)
    if place is None or place.latitude is None or place.longitude is None:
        raise CheckFailedError(f"{OFFICE} is not found")
    plot = await PlotFinder(session).async_find(place.latitude, place.longitude)
    if plot is None:
        raise CheckFailedError(f"no plot under {OFFICE}")
    return f"{place.name}, plot {plot.number}"


CHECKS: dict[str, Callable[[ClientSession], Awaitable[str]]] = {
    "PGE Dystrybucja": check_pge,
    "TAURON Dystrybucja": check_tauron,
    "Energa Operator": check_energa,
    "Enea Operator": check_enea,
    "Stoen Operator": check_stoen,
    "GUGiK geocoder and land register": check_gugik,
}


@dataclass(frozen=True, slots=True)
class Result:
    """How one service answered."""

    service: str
    ok: bool
    details: str
    seconds: float


async def run_check(
    session: ClientSession,
    service: str,
    check: Callable[[ClientSession], Awaitable[str]],
) -> Result:
    """Run one check, catching whatever it raises."""
    started = time.monotonic()
    try:
        async with asyncio.timeout(TIMEOUT):
            details = await check(session)
    except Exception as err:  # noqa: BLE001
        return Result(
            service,
            ok=False,
            details=f"{type(err).__name__}: {err}",
            seconds=time.monotonic() - started,
        )
    return Result(service, ok=True, details=details, seconds=time.monotonic() - started)


async def run_all(
    checks: dict[str, Callable[[ClientSession], Awaitable[str]]],
) -> list[Result]:
    """Run every check, one after another, with Home Assistant's TLS settings."""
    async with ClientSession(connector=TCPConnector(ssl=client_context())) as session:
        return [
            await run_check(session, service, check)
            for service, check in checks.items()
        ]


def render(results: list[Result], moment: datetime) -> str:
    """Return the results as a Markdown report."""
    failed = [result for result in results if not result.ok]
    summary = (
        f"{len(failed)} of {len(results)} services failed"
        if failed
        else f"All {len(results)} services answer"
    )
    lines = [
        f"**{summary}** ({moment:%Y-%m-%d %H:%M} Warsaw time).",
        "",
        "| Service | Result | Details | Time |",
        "| --- | --- | --- | --- |",
    ]
    for result in results:
        details = result.details.replace("|", "\\|").replace("\n", " ")
        mark = "✅" if result.ok else "❌"
        lines.append(
            f"| {result.service} | {mark} | {details} | {result.seconds:.1f} s |"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    """Run the checks, print and save the report; fail if any check failed."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--report", type=Path, help="also write the report here")
    arguments = parser.parse_args()
    results = asyncio.run(run_all(CHECKS))
    report = render(results, datetime.now(TIMEZONE))
    sys.stdout.write(report)
    if arguments.report:
        arguments.report.write_text(report, encoding="utf-8")
    return 0 if all(result.ok for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())
