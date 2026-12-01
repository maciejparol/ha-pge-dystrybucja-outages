"""Tests for reading Enea Operator's pages of outages."""

from datetime import UTC, datetime

import pytest

from custom_components.poland_power_outages.const import TIMEZONE
from custom_components.poland_power_outages.models import (
    InvalidOutageError,
    OutageKind,
)
from custom_components.poland_power_outages.operators.enea.models import (
    parse_block,
    parse_page,
)

from .conftest import FIXTURES

NOW = datetime(2026, 12, 4, 6, 0, tzinfo=UTC)
BLOCK = '<p class="description">x</p><!-- 911e36b6-56c4-40ac-9c1a-151f0ebf2292 -->'


def page(name: str) -> str:
    return (FIXTURES / f"enea/{name}.html").read_text(encoding="utf-8")


def test_planned() -> None:
    found = parse_page(page("planned"), OutageKind.PLANNED, NOW)
    assert (len(found.outages), found.skipped, found.fetched_at) == (3, 1, NOW)
    first, several, cancelled = found.outages
    assert first.id == "1cbcc72c-161d-432e-aa61-c4876070ac4e"
    assert first.area == "Pino Guowo, Stemin"
    assert first.message.startswith("Pino Guowo: ul. Chusany od 1 do 25")
    (window,) = first.windows
    assert window.start == datetime(2026, 12, 4, 8, 0, tzinfo=TIMEZONE)
    assert window.end == datetime(2026, 12, 4, 12, 0, tzinfo=TIMEZONE)
    assert [w.start.day for w in several.windows] == [7, 8]
    assert cancelled.cancelled
    assert not first.cancelled
    assert first.expected_end is None


def test_failures() -> None:
    found = parse_page(page("failures"), OutageKind.FAILURE, NOW)
    ongoing, removed = found.outages
    assert ongoing.kind is OutageKind.FAILURE
    assert ongoing.windows == ()
    assert ongoing.expected_end == datetime(2026, 12, 4, 13, 0, tzinfo=TIMEZONE)
    assert not ongoing.removed
    assert removed.removed


@pytest.mark.parametrize(
    ("block", "message"),
    [
        ('<p class="description">x</p>', "id or places"),
        ("<!-- 911e36b6-56c4-40ac-9c1a-151f0ebf2292 -->", "id or places"),
        (BLOCK, "its time"),
        (
            f"<!-- 2026-12-04, w godz. 2026-12-04 25:00 - 2026-12-04 26:00 -->{BLOCK}",
            "unrecognized time",
        ),
    ],
)
def test_invalid(block: str, message: str) -> None:
    with pytest.raises(InvalidOutageError, match=message):
        parse_block(block, OutageKind.PLANNED)


def test_empty_page() -> None:
    found = parse_page("<html></html>", OutageKind.PLANNED, NOW)
    assert (found.outages, found.skipped) == ((), 0)
