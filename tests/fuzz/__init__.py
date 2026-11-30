"""Fuzz targets, run with ``mise run fuzz``; see CONTRIBUTING.md."""

from collections.abc import Iterable
import gzip
import json
from pathlib import Path
import tempfile
from typing import Any

FIXTURES = Path(__file__).parents[1] / "fixtures"


def feed_snapshot() -> list[dict[str, Any]]:
    """Every entry of an anonymized national snapshot of the feed."""
    with gzip.open(FIXTURES / "pge" / "power_outage_2026-11-30.json.gz", "rt") as file:
        entries: list[dict[str, Any]] = json.load(file)
    return entries


def seed_corpus(inputs: Iterable[str]) -> str:
    """Write ``inputs`` to a new directory, the starting corpus of a fuzzer."""
    directory = Path(tempfile.mkdtemp(prefix="corpus-"))
    for index, text in enumerate(inputs):
        (directory / str(index)).write_text(text, encoding="utf-8")
    return str(directory)
