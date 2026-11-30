"""Tests for the standalone feed collector in tools/collector."""

import gzip
import importlib.util
import io
import json
from pathlib import Path
import sys
from types import ModuleType
from typing import Any
import urllib.error

import pytest

COLLECTOR = Path(__file__).parents[1] / "tools" / "collector" / "pge_collector.py"


@pytest.fixture(scope="module")
def pc() -> ModuleType:
    spec = importlib.util.spec_from_file_location("pge_collector", COLLECTOR)
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def entry(entry_id: int, **fields: Any) -> dict[str, Any]:  # noqa: ANN401
    return {"id": entry_id, "type": 2, "regionIdentifier": "21", **fields}


def test_index_counts_duplicates(pc: ModuleType) -> None:
    feed, duplicates = pc.index_feed([entry(1), entry(2), entry(1, revoked=True)])
    assert set(feed) == {"1", "2"}
    assert feed["1"]["revoked"] is True
    assert duplicates == 1


def test_diff(pc: ModuleType) -> None:
    previous = {
        "1": entry(1, stopAt="09:00"),
        "2": entry(2),
        "10": entry(10, type=1),
    }
    current = {
        "1": entry(1, stopAt="10:00", updatedAt="x"),
        "2": entry(2),
        "3": entry(3),
    }
    records = pc.diff_feeds(previous, current, "T")
    assert [(r["kind"], r["id"]) for r in records] == [
        ("added", 3),
        ("changed", 1),
        ("removed", 10),
    ]
    assert records[0]["entry"] == current["3"]
    assert records[1]["changes"] == {
        "stopAt": {"old": "09:00", "new": "10:00"},
        "updatedAt": {"old": None, "new": "x"},
    }
    assert records[2]["last"] == previous["10"]
    assert records[2]["type"] == 1
    assert all(r["ts"] == "T" for r in records)


class FakeFeed:
    """Stand-in for ``fetch_feed`` that replays a script of responses."""

    def __init__(self, pc: ModuleType, *responses: list[dict[str, Any]] | str) -> None:
        self.pc = pc
        self.responses = list(responses)

    def __call__(self, _url: str, _timeout: float) -> Any:  # noqa: ANN401
        response = self.responses.pop(0)
        if isinstance(response, str):
            raise self.pc.FetchError(response, {"http": 503})
        return response, {"http": 200, "elapsed_ms": 5, "bytes": 1, "cache": "HIT"}


def read_lines(path: Path, pattern: str) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for file in sorted(path.glob(pattern))
        for line in file.read_text().splitlines()
    ]


@pytest.fixture
def no_retries(pc: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pc, "RETRY_DELAYS", ())


def test_polls_changes_and_resume(
    pc: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    no_retries: None,
) -> None:
    fake = FakeFeed(
        pc,
        [entry(1), entry(2, type=1)],
        [entry(1, revoked=True), entry(3)],
        "HTTP 503 Service Unavailable",
    )
    monkeypatch.setattr(pc, "fetch_feed", fake)

    collector = pc.Collector(tmp_path, interval=300, snapshot_every=3600)
    collector.poll()
    collector.poll()
    collector.poll()

    polls = read_lines(tmp_path, "polls-*.jsonl")
    assert [p["ok"] for p in polls] == [True, True, False]
    assert polls[0]["baseline"] is True
    assert polls[0]["failure_ids"] == [2]
    assert polls[0]["by_type"] == {"1": 1, "2": 1}
    assert (polls[1]["added"], polls[1]["changed"], polls[1]["removed"]) == (1, 1, 1)
    assert polls[1]["revoked"] == 1
    assert polls[1]["previous_poll"] == polls[0]["ts"]
    assert polls[2]["error"] == "HTTP 503 Service Unavailable"
    assert polls[2]["attempts"] == 1
    assert [p["snapshot"] for p in polls[:2]] == [True, False]
    assert len(list((tmp_path / "snapshots").glob("*.json.gz"))) == 1

    changes = read_lines(tmp_path, "changes-*.jsonl")
    assert [(c["kind"], c["id"]) for c in changes] == [
        ("added", 3),
        ("changed", 1),
        ("removed", 2),
    ]

    # A restarted collector diffs against the saved state, not from scratch.
    fake.responses = [[entry(1, revoked=True), entry(3), entry(4)]]
    resumed = pc.Collector(tmp_path, interval=300, snapshot_every=3600)
    resumed.load_state()
    resumed.poll()
    last = read_lines(tmp_path, "polls-*.jsonl")[-1]
    assert (last["baseline"], last["added"], last["changed"]) == (False, 1, 0)


def test_unreadable_state_is_ignored(pc: ModuleType, tmp_path: Path) -> None:
    (tmp_path / "state.json.gz").write_bytes(b"not gzip")
    collector = pc.Collector(tmp_path, interval=300, snapshot_every=3600)
    collector.load_state()
    assert collector.previous is None


def test_status(
    pc: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    no_retries: None,
) -> None:
    assert pc.print_status(tmp_path) == 1
    monkeypatch.setattr(pc, "fetch_feed", FakeFeed(pc, [entry(1)], [entry(2)], "boom"))
    collector = pc.Collector(tmp_path, interval=300, snapshot_every=3600)
    for _ in range(3):
        collector.poll()
    capsys.readouterr()

    assert pc.main(["status", "--out", str(tmp_path)]) == 0

    out = capsys.readouterr().out
    assert "Polls:     3 (2 ok, 1 failed)" in out
    assert "Last error" in out
    assert "boom" in out
    assert "added         1" in out


def test_run_once(
    pc: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pc, "fetch_feed", FakeFeed(pc, [entry(1)]))
    assert pc.main(["run", "--out", str(tmp_path / "log"), "--once"]) == 0
    assert (tmp_path / "log" / "state.json.gz").exists()


def test_interval_floor(pc: ModuleType) -> None:
    with pytest.raises(SystemExit):
        pc.parse_args(["run", "--interval", "10"])


class FakeResponse(io.BytesIO):
    """Minimal ``urlopen`` response."""

    def __init__(self, body: bytes, headers: dict[str, str], status: int = 200) -> None:
        super().__init__(body)
        self.status = status
        self.headers = headers


@pytest.mark.parametrize(
    ("body", "headers", "message"),
    [
        (b"<html>", {"Content-Type": "text/html"}, "non-JSON response"),
        (b"{", {"Content-Type": "application/json"}, "invalid JSON"),
        (b'{"a": 1}', {"Content-Type": "application/json"}, "unexpected payload"),
        (b"[1]", {"Content-Type": "application/json"}, "unexpected payload"),
        (
            b"garbage",
            {"Content-Type": "application/json", "Content-Encoding": "gzip"},
            "corrupt gzip",
        ),
    ],
)
def test_fetch_validation(
    pc: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    body: bytes,
    headers: dict[str, str],
    message: str,
) -> None:
    monkeypatch.setattr(
        pc.urllib.request, "urlopen", lambda *_a, **_k: FakeResponse(body, headers)
    )
    with pytest.raises(pc.FetchError, match=message):
        pc.fetch_feed("https://example.invalid", 1)


def test_fetch_decompresses_gzip(
    pc: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    body = gzip.compress(json.dumps([{"id": 1}]).encode())
    headers = {"Content-Type": "application/json", "Content-Encoding": "gzip"}
    monkeypatch.setattr(
        pc.urllib.request, "urlopen", lambda *_a, **_k: FakeResponse(body, headers)
    )
    entries, meta = pc.fetch_feed("https://example.invalid", 1)
    assert entries == [{"id": 1}]
    assert meta["bytes"] == len(b'[{"id": 1}]')


def test_fetch_http_error(pc: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_args: Any, **_kwargs: Any) -> None:  # noqa: ANN401
        raise urllib.error.HTTPError("u", 403, "Forbidden", {}, None)  # type: ignore[arg-type]

    monkeypatch.setattr(pc.urllib.request, "urlopen", refuse)
    with pytest.raises(pc.FetchError, match="HTTP 403 Forbidden") as caught:
        pc.fetch_feed("https://example.invalid", 1)
    assert caught.value.meta == {"http": 403}
