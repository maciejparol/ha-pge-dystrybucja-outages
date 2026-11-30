"""Fuzz the reading of PGE's outage feed.

Real entries are mutated: values replaced by others of any type, keys
removed. An unreadable entry must be rejected with InvalidOutageError, which
skips it; any other exception would fail the whole update.
"""

from collections.abc import Callable
import copy
import sys
from typing import Any

import atheris

from . import feed_snapshot

with atheris.instrument_imports(include=["custom_components.poland_power_outages"]):
    from custom_components.poland_power_outages.models import (
        InvalidOutageError,
        Outage,
    )
    from custom_components.poland_power_outages.operators.pge.feed import parse_entry

ENTRIES = feed_snapshot()
MUTATIONS = 4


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


def mutate(entry: dict[str, Any], provider: atheris.FuzzedDataProvider) -> None:
    for _ in range(provider.ConsumeIntInRange(1, MUTATIONS)):
        places = slots(entry)
        if not places:
            return
        container, key = places[provider.ConsumeIntInRange(0, len(places) - 1)]
        if isinstance(container, dict) and provider.ConsumeBool():
            del container[key]
        else:
            container[key] = value(provider)


def test_one_input(data: bytes) -> None:
    provider = atheris.FuzzedDataProvider(data)
    entry = copy.deepcopy(ENTRIES[provider.ConsumeIntInRange(0, len(ENTRIES) - 1)])
    mutate(entry, provider)
    try:
        outage = parse_entry(entry)
    except InvalidOutageError:
        return
    assert isinstance(outage, Outage)
    assert outage.windows
    starts = [window.start for window in outage.windows]
    assert starts == sorted(starts)


def main() -> None:
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
