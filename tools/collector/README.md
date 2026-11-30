# Outage feed collector

A standalone recorder of the PGE Dystrybucja outage feed. It polls the feed
every 5 minutes and writes a lossless change log, so that the lifecycle of
outages can be studied offline: when failures are published, whether their
expected end moves, when entries get revoked and when they disappear. That
behaviour drives the event logic of the integration.

It is a single file using only the Python standard library and runs on
Python 3.9 or newer, so any always-on machine will do.

## Running it

Pick one of the options below and let it run for at least a week, ideally two.

### systemd (recommended)

```sh
sudo mkdir -p /opt/pge-collector
sudo cp pge_collector.py /opt/pge-collector/
sudo cp pge-collector.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now pge-collector
journalctl -u pge-collector -f        # watch the first polls
```

Data goes to `/var/lib/pge-collector`. The unit runs as a throwaway user
with a read-only system and no access to home directories.

### Docker

```sh
docker compose up -d                  # in this directory
docker compose logs -f
```

Data goes to `./pge-log`. `docker compose down` stops it cleanly.

### Plain shell

```sh
nohup python3 pge_collector.py run --out ~/pge-log > ~/pge-collector.log 2>&1 &
```

## Checking on it

```sh
python3 pge_collector.py status --out /var/lib/pge-collector
```

prints the number of polls and failures, the last error, the current state
of the feed and how many entries were added, changed and removed so far.

## Handing over the data

```sh
sudo tar czf pge-log.tgz -C /var/lib/pge-collector .
```

Expect roughly 2–3 MB per day, most of it periodic snapshots.

## Output

All timestamps are UTC; files rotate daily.

| File | Content |
| --- | --- |
| `polls-YYYY-MM-DD.jsonl` | One line per poll: HTTP status, timing, cache header, entry counts per type, ids of active failures, number of changes, errors. |
| `changes-YYYY-MM-DD.jsonl` | One line per change: `added` (with the full entry), `changed` (old and new value of each field), `removed` (with the last known entry). |
| `snapshots/*.json.gz` | The raw feed, every 6 hours and on every start. |
| `state.json.gz` | The last feed, so a restart resumes the diff instead of starting over. |

## Options

| Option | Default | |
| --- | --- | --- |
| `--out DIR` | `pge-log` | Output directory. |
| `--interval S` | `300` | Seconds between polls. The server caches the feed for 300 s, so polling faster only returns the same data. |
| `--snapshot-every S` | `21600` | Seconds between raw snapshots. |
| `--once` | | Poll once and exit. |

A failed poll is retried after 15 and 45 seconds and then recorded as failed.
An HTML answer is reported separately because it most likely means the
site's bot protection has started to cover the API as well.
