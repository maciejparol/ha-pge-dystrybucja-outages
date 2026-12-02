"""Fuzz targets, run with ``mise run fuzz``; see CONTRIBUTING.md."""

from collections.abc import Iterable
import gzip
import json
from pathlib import Path
import tempfile
from typing import Any

FIXTURES = Path(__file__).parents[1] / "fixtures"
CORPUS = Path(__file__).parents[2] / ".corpus"


def load_fixture(name: str) -> Any:  # noqa: ANN401
    """Load a JSON fixture."""
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def feed_snapshot() -> list[dict[str, Any]]:
    """Every entry of an anonymized national snapshot of the feed."""
    with gzip.open(FIXTURES / "pge" / "power_outage_2026-11-30.json.gz", "rt") as file:
        entries: list[dict[str, Any]] = json.load(file)
    return entries


def recorded(operator: str) -> list[Any]:
    """Return what ``mise run corpus:record`` kept of an operator, if anything.

    The corpus holds real outages and stays on the machine that recorded it;
    where there is none, as in CI, the fixtures seed the fuzzers alone.
    """
    path = CORPUS / f"{operator}.jsonl"
    if not path.is_file():
        return []
    with path.open(encoding="utf-8") as file:
        return [json.loads(line)["unit"] for line in file if line.strip()]


def seed_corpus(inputs: Iterable[str]) -> str:
    """Write ``inputs`` to a new directory, the starting corpus of a fuzzer."""
    directory = Path(tempfile.mkdtemp(prefix="corpus-"))
    for index, text in enumerate(inputs):
        (directory / str(index)).write_text(text, encoding="utf-8")
    return str(directory)
