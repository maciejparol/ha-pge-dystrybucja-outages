#!/usr/bin/env python3
"""Record the PGE Dystrybucja outage feed over time.

Polls the feed at a fixed interval and writes a lossless log of added,
changed and removed entries. See README.md for usage and the output format.
Standard library only; Python 3.9 or newer.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Iterable, Iterator
from datetime import datetime, timezone
import gzip
import http.client
import json
import logging
import os
from pathlib import Path
import signal
import sys
import threading
import time
from typing import Any
import urllib.error
import urllib.request

__version__ = "1.0.0"

FEED_URL = "https://power-outage.gkpge.pl/api/power-outage"
USER_AGENT = f"ha-pge-dystrybucja-outages-collector/{__version__}"
REQUEST_TIMEOUT = 60
RETRY_DELAYS = (15, 45)
MIN_INTERVAL = 60  # the feed is cached for 300 s; polling faster gains nothing
FAILURE_TYPE = 1

Entry = dict[str, Any]
Feed = dict[str, Entry]

_LOGGER = logging.getLogger("pge_collector")


class FetchError(Exception):
    """The feed could not be fetched or did not look like the outage feed."""

    def __init__(self, message: str, meta: dict[str, Any] | None = None) -> None:
        """Keep whatever HTTP metadata is known alongside the message."""
        super().__init__(message)
        self.meta = meta or {}


def utc_now() -> datetime:
    """Return the current time in UTC."""
    return datetime.now(timezone.utc)


def isoformat(moment: datetime) -> str:
    """Format a UTC time as ``2026-11-30T07:12:31Z``."""
    return moment.isoformat(timespec="seconds").replace("+00:00", "Z")


def fetch_feed(url: str, timeout: float) -> tuple[list[Entry], dict[str, Any]]:
    """Download the feed and validate its shape."""
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
        },
    )
    started = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read()
            status = response.status
            headers = response.headers
    except urllib.error.HTTPError as err:
        raise FetchError(f"HTTP {err.code} {err.reason}", {"http": err.code}) from err
    except (urllib.error.URLError, http.client.HTTPException, OSError) as err:
        raise FetchError(f"{type(err).__name__}: {err}") from err

    meta: dict[str, Any] = {
        "http": status,
        "elapsed_ms": round((time.monotonic() - started) * 1000),
        "content_type": headers.get("Content-Type"),
        "last_modified": headers.get("Last-Modified"),
        "cache": headers.get("X-Nginx-Cache"),
        "server_date": headers.get("Date"),
    }
    if headers.get("Content-Encoding", "").lower() == "gzip":
        try:
            body = gzip.decompress(body)
        except (OSError, EOFError) as err:
            raise FetchError(f"corrupt gzip body: {err}", meta) from err
    meta["bytes"] = len(body)

    if "json" not in (meta["content_type"] or "").lower():
        snippet = body[:160].decode("utf-8", "replace")
        raise FetchError(
            f"non-JSON response ({meta['content_type']}): {snippet!r}", meta
        )
    try:
        payload = json.loads(body)
    except ValueError as err:
        raise FetchError(f"invalid JSON: {err}", meta) from err
    if not isinstance(payload, list) or not all(
        isinstance(entry, dict) and "id" in entry for entry in payload
    ):
        raise FetchError(
            "unexpected payload shape (expected a list of entries with an id)", meta
        )
    return payload, meta


def index_feed(entries: Iterable[Entry]) -> tuple[Feed, int]:
    """Key entries by id; return the index and the number of duplicate ids."""
    feed: Feed = {}
    duplicates = 0
    for entry in entries:
        key = str(entry["id"])
        if key in feed:
            duplicates += 1
        feed[key] = entry
    return feed, duplicates


def _sort_key(key: str) -> tuple[int, str]:
    return (int(key), key) if key.isdigit() else (sys.maxsize, key)


def diff_feeds(previous: Feed, current: Feed, timestamp: str) -> list[dict[str, Any]]:
    """Describe how ``current`` differs from ``previous``, entry by entry."""
    records: list[dict[str, Any]] = []

    def base(kind: str, key: str, entry: Entry) -> dict[str, Any]:
        return {
            "ts": timestamp,
            "kind": kind,
            "id": entry.get("id", key),
            "type": entry.get("type"),
            "region": entry.get("regionIdentifier"),
        }

    records.extend(
        {**base("added", key, current[key]), "entry": current[key]}
        for key in sorted(current.keys() - previous.keys(), key=_sort_key)
    )
    for key in sorted(previous.keys() & current.keys(), key=_sort_key):
        old, new = previous[key], current[key]
        if old == new:
            continue
        changes = {
            field: {"old": old.get(field), "new": new.get(field)}
            for field in sorted(old.keys() | new.keys())
            if old.get(field) != new.get(field)
        }
        records.append({**base("changed", key, new), "changes": changes})
    records.extend(
        {**base("removed", key, previous[key]), "last": previous[key]}
        for key in sorted(previous.keys() - current.keys(), key=_sort_key)
    )
    return records


class Collector:
    """Poll the feed and persist polls, changes, snapshots and resume state."""

    def __init__(
        self,
        out_dir: Path,
        interval: float,
        snapshot_every: float,
        url: str = FEED_URL,
    ) -> None:
        """Prepare a collector writing into ``out_dir``."""
        self.out_dir = out_dir
        self.interval = interval
        self.snapshot_every = snapshot_every
        self.url = url
        self.stop_event = threading.Event()
        self.snapshot_dir = out_dir / "snapshots"
        self.state_path = out_dir / "state.json.gz"
        self.previous: Feed | None = None
        self.previous_poll_at: str | None = None
        self.last_snapshot_at: datetime | None = None

    def load_state(self) -> None:
        """Resume from the last saved feed so the first poll diffs against it."""
        if not self.state_path.exists():
            return
        try:
            with gzip.open(self.state_path, "rt", encoding="utf-8") as handle:
                state = json.load(handle)
        except (OSError, EOFError, ValueError) as err:
            _LOGGER.warning(
                "Ignoring unreadable state file %s: %s", self.state_path, err
            )
            return
        self.previous = state.get("entries")
        self.previous_poll_at = state.get("saved_at")
        _LOGGER.info(
            "Resuming from state saved at %s (%d entries)",
            self.previous_poll_at,
            len(self.previous or {}),
        )

    def save_state(self, feed: Feed, timestamp: str) -> None:
        """Persist the feed as the baseline for the next run."""
        write_json_gz(self.state_path, {"saved_at": timestamp, "entries": feed})

    def append(
        self, prefix: str, moment: datetime, records: list[dict[str, Any]]
    ) -> None:
        """Append records to the day's ``<prefix>-YYYY-MM-DD.jsonl``."""
        if not records:
            return
        path = self.out_dir / f"{prefix}-{moment:%Y-%m-%d}.jsonl"
        with path.open("a", encoding="utf-8") as handle:
            for record in records:
                handle.write(
                    json.dumps(record, ensure_ascii=False, separators=(",", ":"))
                )
                handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())

    def maybe_snapshot(self, entries: list[Entry], moment: datetime) -> bool:
        """Store the raw feed if the last snapshot is old enough."""
        due = (
            self.last_snapshot_at is None
            or (moment - self.last_snapshot_at).total_seconds() >= self.snapshot_every
        )
        if not due:
            return False
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)
        write_json_gz(self.snapshot_dir / f"{moment:%Y-%m-%dT%H%M%SZ}.json.gz", entries)
        self.last_snapshot_at = moment
        return True

    def fetch_with_retries(self) -> tuple[list[Entry], dict[str, Any], int]:
        """Fetch the feed, retrying a couple of times within one poll."""
        delays: tuple[float | None, ...] = (*RETRY_DELAYS, None)
        for attempt, delay in enumerate(delays, start=1):
            try:
                entries, meta = fetch_feed(self.url, REQUEST_TIMEOUT)
            except FetchError as err:  # noqa: PERF203
                err.meta["attempts"] = attempt
                if delay is None or self.stop_event.is_set():
                    raise
                _LOGGER.warning("Fetch failed (%s), retrying in %ss", err, delay)
                if self.stop_event.wait(delay):
                    raise
            else:
                return entries, meta, attempt
        raise AssertionError("unreachable")  # pragma: no cover

    def poll(self) -> None:
        """Fetch the feed once and record the poll and what changed."""
        moment = utc_now()
        timestamp = isoformat(moment)
        record: dict[str, Any] = {
            "ts": timestamp,
            "previous_poll": self.previous_poll_at,
        }
        try:
            entries, meta, attempts = self.fetch_with_retries()
        except FetchError as err:
            record.update(ok=False, error=str(err), **err.meta)
            self.append("polls", moment, [record])
            _LOGGER.error("Poll failed: %s", err)  # noqa: TRY400
            return

        feed, duplicates = index_feed(entries)
        changes = (
            diff_feeds(self.previous, feed, timestamp)
            if self.previous is not None
            else []
        )
        kinds = Counter(change["kind"] for change in changes)
        types = Counter(str(entry.get("type")) for entry in entries)
        record.update(
            ok=True,
            attempts=attempts,
            **meta,
            count=len(entries),
            duplicate_ids=duplicates,
            by_type=dict(sorted(types.items())),
            revoked=sum(1 for entry in entries if entry.get("revoked")),
            failure_ids=sorted(
                entry["id"] for entry in entries if entry.get("type") == FAILURE_TYPE
            ),
            added=kinds["added"],
            changed=kinds["changed"],
            removed=kinds["removed"],
            baseline=self.previous is None,
        )
        record["snapshot"] = self.maybe_snapshot(entries, moment)

        self.append("changes", moment, changes)
        self.append("polls", moment, [record])
        self.save_state(feed, timestamp)
        self.previous = feed
        self.previous_poll_at = timestamp
        _LOGGER.info(
            "Poll ok: %d entries %s, +%d ~%d -%d (%d ms, cache %s)",
            len(entries),
            record["by_type"],
            kinds["added"],
            kinds["changed"],
            kinds["removed"],
            meta["elapsed_ms"],
            meta.get("cache"),
        )

    def run(self, *, once: bool = False) -> None:
        """Poll at a fixed rate until stopped (or once)."""
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.load_state()
        _LOGGER.info(
            "Collecting %s every %ss into %s",
            self.url,
            self.interval,
            self.out_dir.resolve(),
        )
        next_run = time.monotonic()
        while not self.stop_event.is_set():
            self.poll()
            if once:
                return
            next_run += self.interval
            # If a poll overran the interval, skip the missed slots instead of bursting.
            now = time.monotonic()
            while next_run <= now:
                next_run += self.interval
            self.stop_event.wait(next_run - now)
        _LOGGER.info("Stopped")


def write_json_gz(path: Path, data: object) -> None:
    """Write gzip-compressed JSON atomically."""
    temporary = path.with_name(path.name + ".tmp")
    with gzip.open(temporary, "wt", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, separators=(",", ":"))
    temporary.replace(path)


def read_jsonl(paths: Iterable[Path]) -> Iterator[dict[str, Any]]:
    """Yield the records of JSON Lines files in order."""
    for path in paths:
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                if stripped := line.strip():
                    yield json.loads(stripped)


def print_status(out_dir: Path) -> int:
    """Print a summary of what has been collected; non-zero if nothing."""
    poll_files = sorted(out_dir.glob("polls-*.jsonl"))
    if not poll_files:
        print(f"No polls recorded in {out_dir}")
        return 1
    polls = list(read_jsonl(poll_files))
    ok = [poll for poll in polls if poll.get("ok")]
    failed = [poll for poll in polls if not poll.get("ok")]
    changes = Counter(
        (change["kind"], change.get("type"))
        for change in read_jsonl(sorted(out_dir.glob("changes-*.jsonl")))
    )
    size = sum(path.stat().st_size for path in out_dir.rglob("*") if path.is_file())

    print(f"Polls:     {len(polls)} ({len(ok)} ok, {len(failed)} failed)")
    print(f"First:     {polls[0]['ts']}")
    print(f"Last:      {polls[-1]['ts']} ({'ok' if polls[-1].get('ok') else 'FAILED'})")
    if ok:
        last = ok[-1]
        print(f"Feed now:  {last['count']} entries, by type {last['by_type']}")
        print(f"Failures:  {len(last['failure_ids'])} active ids")
    if failed:
        print(f"Last error ({failed[-1]['ts']}): {failed[-1].get('error')}")
    print("Changes:")
    for kind in ("added", "changed", "removed"):
        per_type = {t: n for (k, t), n in sorted(changes.items(), key=str) if k == kind}
        print(f"  {kind:<8} {sum(per_type.values()):>6}  by type {per_type}")
    print(f"Disk:      {size / 1_048_576:.1f} MiB in {out_dir}")
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse the command line."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="poll the feed until stopped")
    run.add_argument(
        "--out", type=Path, default=Path("pge-log"), help="output directory"
    )
    run.add_argument(
        "--interval",
        type=float,
        default=300,
        help="seconds between polls (default: 300)",
    )
    run.add_argument(
        "--snapshot-every",
        type=float,
        default=6 * 3600,
        help="seconds between raw snapshots (default: 21600)",
    )
    run.add_argument("--url", default=FEED_URL, help=argparse.SUPPRESS)
    run.add_argument("--once", action="store_true", help="poll once and exit")
    run.add_argument("-v", "--verbose", action="store_true", help="debug logging")

    status = commands.add_parser("status", help="summarize what has been collected")
    status.add_argument(
        "--out", type=Path, default=Path("pge-log"), help="output directory"
    )

    args = parser.parse_args(argv)
    if args.command == "run" and args.interval < MIN_INTERVAL:
        parser.error(f"--interval must be at least {MIN_INTERVAL} s")
    return args


def main(argv: list[str] | None = None) -> int:
    """Run the command line interface."""
    args = parse_args(argv)
    if args.command == "status":
        return print_status(args.out)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    collector = Collector(args.out, args.interval, args.snapshot_every, args.url)

    def request_stop(signum: int, _frame: object) -> None:
        _LOGGER.info("Received %s, finishing", signal.Signals(signum).name)
        collector.stop_event.set()

    signal.signal(signal.SIGINT, request_stop)
    signal.signal(signal.SIGTERM, request_stop)
    collector.run(once=args.once)
    return 0


if __name__ == "__main__":
    sys.exit(main())
