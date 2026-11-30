# PGE Dystrybucja for Home Assistant

[![CI](https://github.com/maciejparol/ha-pge-dystrybucja/actions/workflows/ci.yml/badge.svg)](https://github.com/maciejparol/ha-pge-dystrybucja/actions/workflows/ci.yml)

Planned power outages and current failures announced by
[PGE Dystrybucja](https://pgedystrybucja.pl/wylaczenia) for your address, in
Home Assistant.

> 🇵🇱 Integracja pokazuje planowane wyłączenia prądu i bieżące awarie PGE
> Dystrybucja dla wybranego adresu. Interfejs jest dostępny po polsku.

> [!WARNING]
> Work in progress: not usable yet. The data source and matching are done;
> the Home Assistant side is being built.

## How it works

- **Data source.** The public outage feed behind the PGE Dystrybucja outage
  pages. No account or API key is needed. The integration polls only the feed
  of your distribution region, which keeps each request to tens of kilobytes.
- **Matching by TERYT.** PGE publishes affected addresses with official TERYT
  codes (locality SIMC, street ULIC) and free-text house number lists such as
  `"posesje od nr 1 do 17"` or `"nr parzyste od 2 do 18"`. The integration
  compares codes rather than map shapes and parses the house number lists.
  The outage outlines in the feed are too rough to tell whether a given house
  is affected.
- **Address lookup.** During setup the address you type is resolved to TERYT
  codes with the public geocoding service of
  [GUGiK](https://www.geoportal.gov.pl/). That is the only time the address
  leaves Home Assistant.
- **Unknown cases are reported, not hidden.** Where PGE's wording cannot be
  interpreted, the outage is reported as *uncertain*, so you get a false
  alarm at worst rather than a missed outage.

## Roadmap

- [x] Feed client, data model and house number parser
- [x] TERYT-based address matching and region detection
- [ ] Config flow: address lookup, region detection, options
- [ ] Entities: failure and outage binary sensors, next planned outage, calendar
- [ ] Events for new, changed and revoked outages
- [ ] Notification blueprint
- [ ] Diagnostics, translations (English, Polish), HACS release

## Development

```sh
uv sync                    # Python 3.14 and the Home Assistant test harness
uv run pytest --cov
uv run ruff check . && uv run ruff format --check .
uv run mypy
```

`tools/collector` holds a standalone recorder of the feed, used to study how
outages evolve over time. See its [README](tools/collector/README.md).

## Disclaimer

This is an unofficial project, not affiliated with or endorsed by PGE
Dystrybucja S.A. The feed it reads is undocumented and may change without
notice. Do not rely on it for anything safety-critical.

## License

[MIT](LICENSE)
