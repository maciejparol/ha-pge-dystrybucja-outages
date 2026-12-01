"""Tests for the daily check of the operators' services, without the network."""

import asyncio
from datetime import datetime
import importlib.util
from pathlib import Path
import sys
from types import ModuleType

from aiohttp import ClientSession
import pytest

from custom_components.poland_power_outages.const import TIMEZONE

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="module")
def live_check() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "live_check", ROOT / "scripts" / "live_check.py"
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def answers(_session: ClientSession) -> str:
    return "12 outages"


async def breaks(_session: ClientSession) -> str:
    raise ValueError("no list | here")


async def hangs(_session: ClientSession) -> str:
    await asyncio.sleep(10)
    return "never"


def test_report(live_check: ModuleType) -> None:
    results = [
        live_check.Result("A", ok=True, details="12 outages", seconds=0.42),
        live_check.Result("B", ok=False, details="Error: a | b", seconds=1.0),
    ]
    report = live_check.render(results, datetime(2026, 12, 4, 6, 5, tzinfo=TIMEZONE))
    assert report.startswith("**1 of 2 services failed** (2026-12-04 06:05")
    assert "| A | ✅ | 12 outages | 0.4 s |" in report
    assert "| B | ❌ | Error: a \\| b | 1.0 s |" in report
    assert live_check.render(results[:1], datetime.now(TIMEZONE)).startswith(
        "**All 1 services answer**"
    )


async def test_checks_are_caught(
    live_check: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(live_check, "TIMEOUT", 0.01)
    results = await live_check.run_all({"A": answers, "B": breaks, "C": hangs})
    assert [(r.service, r.ok) for r in results] == [
        ("A", True),
        ("B", False),
        ("C", False),
    ]
    assert results[1].details == "ValueError: no list | here"
    assert results[2].details.startswith("TimeoutError")


def test_readable(live_check: ModuleType) -> None:
    assert live_check._readable(10, 0) == "10 outages"
    assert live_check._readable(10, 2) == "10 outages, 2 unreadable"
    with pytest.raises(live_check.CheckFailedError, match="3 of 5"):
        live_check._readable(2, 3)


@pytest.mark.parametrize(("check", "code"), [(answers, 0), (breaks, 1)])
def test_main(
    live_check: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    check: object,
    code: int,
) -> None:
    monkeypatch.setattr(live_check, "CHECKS", {"A": check})
    report = tmp_path / "report.md"
    monkeypatch.setattr(sys, "argv", ["live_check.py", "--report", str(report)])
    assert live_check.main() == code
    assert "| A |" in report.read_text(encoding="utf-8")
