"""Fuzz the reading of every operator's outages.

Real entries are mutated: values replaced by others of any type, keys
removed, or, in Enea's pages, text spliced into an outage's block. An
unreadable entry must be rejected with InvalidOutageError, which skips it;
any other exception would fail the whole update.
"""

from collections.abc import Callable
import copy
from dataclasses import dataclass
from datetime import datetime
import re
import sys
from typing import Any

import atheris

from . import FIXTURES, feed_snapshot, load_fixture, recorded

with atheris.instrument_imports(include=["custom_components.poland_power_outages"]):
    from custom_components.poland_power_outages.const import TIMEZONE
    from custom_components.poland_power_outages.models import (
        InvalidOutageError,
        OutageKind,
        TimeWindow,
    )
    from custom_components.poland_power_outages.operators.enea.models import (
        parse_block,
    )
    from custom_components.poland_power_outages.operators.energa.models import (
        parse_shutdown,
    )
    from custom_components.poland_power_outages.operators.pge.feed import parse_entry
    from custom_components.poland_power_outages.operators.stoen.models import (
        parse_failure,
        parse_planned,
    )
    from custom_components.poland_power_outages.operators.tauron.models import (
        parse_item,
    )

MUTATIONS = 4
SPLICE = 64
FETCHED_AT = datetime(2026, 12, 1, 12, tzinfo=TIMEZONE)
_BLOCK = '<div class="unpl block info">'


@dataclass(frozen=True, slots=True)
class Source:
    """Entries of one operator and how the integration reads one."""

    entries: list[Any]
    read: Callable[[Any], tuple[TimeWindow, ...] | None]
    """Return the windows of the outage read; ``None`` if it is not one."""


def _stoen_failure(entry: object) -> tuple[TimeWindow, ...] | None:
    failure = parse_failure(entry, FETCHED_AT)
    return failure.windows if failure is not None else None


def _stoen_failures() -> list[Any]:
    lists = ("failures_lv", "failures_hv", "extensive")
    return [
        item for name in lists for item in load_fixture(f"stoen/{name}.json")["items"]
    ]


def _tauron_items() -> list[Any]:
    answers = ("address_outages", "commune_outages")
    fixtures = [
        item
        for name in answers
        for item in load_fixture(f"tauron/{name}.json")["OutageItems"]
    ]
    return fixtures + [unit["item"] for unit in recorded("tauron")]


def _recorded_stoen(kind: str) -> list[Any]:
    return [unit["item"] for unit in recorded("stoen") if unit["list"] == kind]


SOURCES = (
    Source(
        [*feed_snapshot(), *recorded("pge")], lambda entry: parse_entry(entry).windows
    ),
    Source(_tauron_items(), lambda entry: parse_item(entry).windows),
    Source(
        [
            *load_fixture("energa/list.json")["document"]["payload"]["shutdowns"],
            *recorded("energa"),
        ],
        lambda entry: parse_shutdown(entry).windows,
    ),
    Source(
        [*load_fixture("stoen/planned.json"), *_recorded_stoen("planned")],
        lambda entry: parse_planned(entry).windows,
    ),
    Source([*_stoen_failures(), *_recorded_stoen("failures")], _stoen_failure),
)


def _enea_blocks() -> list[tuple[str, OutageKind]]:
    pages = {"planned": OutageKind.PLANNED, "failures": OutageKind.FAILURE}
    blocks = [
        (block, kind)
        for name, kind in pages.items()
        for block in (FIXTURES / "enea" / f"{name}.html")
        .read_text(encoding="utf-8")
        .split(_BLOCK)[1:]
    ]
    return blocks + [
        (unit["block"], OutageKind(unit["kind"])) for unit in recorded("enea")
    ]


ENEA_BLOCKS = _enea_blocks()


def value(provider: atheris.FuzzedDataProvider, depth: int = 0) -> object:
    """Any JSON value: a scalar, or a short list or object of more values."""

    def size() -> range:
        return range(provider.ConsumeIntInRange(0, 3))

    choices: list[Callable[[], object]] = [
        lambda: None,
        provider.ConsumeBool,
        lambda: provider.ConsumeInt(4),
        provider.ConsumeRegularFloat,
        lambda: provider.ConsumeUnicodeNoSurrogates(24),
    ]
    if depth < 2:
        choices += [
            lambda: [value(provider, depth + 1) for _ in size()],
            lambda: {
                provider.ConsumeUnicodeNoSurrogates(12): value(provider, depth + 1)
                for _ in size()
            },
        ]
    return provider.PickValueInList(choices)()


def slots(node: object) -> list[tuple[Any, Any]]:
    """Every (container, key or index) in a JSON tree."""
    found: list[tuple[Any, Any]] = []
    if isinstance(node, dict):
        for key, child in node.items():
            found.append((node, key))
            found.extend(slots(child))
    elif isinstance(node, list):
        for index, child in enumerate(node):
            found.append((node, index))
            found.extend(slots(child))
    return found


def mutate(entry: object, provider: atheris.FuzzedDataProvider) -> object:
    """Mutate an entry in place, or now and then replace it whole; return it."""
    if not provider.ConsumeIntInRange(0, 15):
        return value(provider)
    for _ in range(provider.ConsumeIntInRange(1, MUTATIONS)):
        places = slots(entry)
        if not places:
            break
        container, key = places[provider.ConsumeIntInRange(0, len(places) - 1)]
        if isinstance(container, dict) and provider.ConsumeBool():
            del container[key]
        else:
            container[key] = value(provider)
    return entry


def splice(text: str, provider: atheris.FuzzedDataProvider) -> str:
    """Replace a piece of the text, perhaps an empty one, with fuzzed text."""
    for _ in range(provider.ConsumeIntInRange(1, MUTATIONS)):
        start = provider.ConsumeIntInRange(0, len(text))
        end = provider.ConsumeIntInRange(start, min(len(text), start + SPLICE))
        text = text[:start] + provider.ConsumeUnicodeNoSurrogates(SPLICE) + text[end:]
    return text


def check_windows(windows: tuple[TimeWindow, ...]) -> None:
    assert windows
    starts = [window.start for window in windows]
    assert starts == sorted(starts)


def check_enea(provider: atheris.FuzzedDataProvider) -> None:
    index = provider.ConsumeIntInRange(0, len(ENEA_BLOCKS) - 1)
    block, kind = ENEA_BLOCKS[index]
    try:
        outage = parse_block(splice(block, provider), kind)
    except InvalidOutageError:
        return
    assert outage.windows or outage.expected_end is not None
    assert re.fullmatch(r"[0-9a-f-]{36}", outage.id)
    if outage.windows:
        check_windows(outage.windows)


def test_one_input(data: bytes) -> None:
    provider = atheris.FuzzedDataProvider(data)
    index = provider.ConsumeIntInRange(0, len(SOURCES))
    if index == len(SOURCES):
        check_enea(provider)
        return
    source = SOURCES[index]
    entry = copy.deepcopy(
        source.entries[provider.ConsumeIntInRange(0, len(source.entries) - 1)]
    )
    try:
        windows = source.read(mutate(entry, provider))
    except InvalidOutageError:
        return
    if windows is not None:
        check_windows(windows)


def main() -> None:
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
