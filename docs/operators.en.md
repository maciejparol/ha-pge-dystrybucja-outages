# Operators and how it works

Electricity in Poland is delivered by five large distribution system
operators, each in its own area, and each publishes its outages in its own
way. The integration reads them one by one:

| Operator | Area |
| --- | --- |
| PGE Dystrybucja | eastern and central Poland, part of Warsaw |
| TAURON Dystrybucja | southern Poland |
| Energa Operator | northern and central Poland |
| Enea Operator | western Poland |
| Stoen Operator | Warsaw |

Your electricity bill names your operator. The small local operators of
industrial estates and railways publish no outage lists and are not covered.

Every address is first looked up once, during setup, in the public geocoder
of [GUGiK](https://www.geoportal.gov.pl/), which gives its
[TERYT](https://eteryt.stat.gov.pl/) codes, and in GUGiK's land register
service, which gives the plot of land under the house. Neither is asked
again.

## PGE Dystrybucja

PGE Dystrybucja publishes its outages, planned and unplanned, as a public
list behind [its outage pages](https://pgedystrybucja.pl/wylaczenia/planowane-wylaczenia).
Each entry names the affected localities and streets with their TERYT codes,
and the affected houses as free text: `33, 33b, 34`, `od nr 1 do 27`,
`2-34 parzyste 1-15 nieparzyste`, `K/520`…

1. **Region.** The integration finds which of PGE's distribution regions
   serves the address from outages published around it, remembers it and
   checks it again daily.
2. **Updates.** Every 5 minutes it downloads that region's list (tens of
   kilobytes) and matches every entry against the address: the locality and
   street by code, the house number, or the plot under the house, against
   PGE's list.

## TAURON Dystrybucja

TAURON Dystrybucja's outage service knows every locality and street by its
TERYT codes, and where it knows the houses an outage affects, it lists them.
The places themselves are written by hand, each region in its own way:
`Gliwice: Okrzei 6, 6 A`, `Opole ul. Krapkowicka 15-19 i 14-18a`, villages
with numbers only, hamlets, plots.

1. **Setup.** The address is looked up in TAURON's register by its TERYT
   codes, and once by its house number, to find TAURON's own id of the house.
   If TAURON says it does not serve the address, a repair says so.
2. **Updates.** Every 5 minutes the outages of the address's commune are
   downloaded, shared by all addresses in it.
3. **Matching.** An outage that lists the house is at the address. Any other
   outage's text is searched for the locality, then for the street within
   that locality's part of the text, then for the house number after the
   street. The plot under the house counts as the house; other plots,
   estates, hamlets and prose make it *uncertain*.

## Energa Operator

Energa publishes every outage of its area in one list, with the county's
TERYT code and the commune's name, and the affected places as text written
from its records: a locality, then *ulica* or *ulice* and its streets with
their houses, or the houses right after a locality without streets:
`Droszew ulica Kościelna 11, 14, Gałązki Wielkie 4, od 7 do 10`. Plots carry
their precinct, `0008.78/1`.

1. **Setup.** Nothing is sent to Energa: it has no register to look the
   address up in.
2. **Updates.** Every 5 minutes Energa's outages page is read to see whether
   the list has changed; the list itself, about half a megabyte, is
   downloaded only then, and shared by all addresses.
3. **Matching.** An outage in the address's county and commune is read place
   by place: the locality and street by name, the house number or the plot,
   in its precinct, against what is listed. Until Energa has published an
   outage in the address's county, a repair says it is not known yet whether
   Energa serves it.

## Enea Operator

Enea publishes the planned outages and the failures of each of its 31
distribution districts on pages of its own, with the times written for
machines and the places written by hand, as TAURON's are:
`Przeźmierowo: ul. Magazynowa od 1 do 25 nieparzyste, ul. Lotnicza 3`.
A failure gives only its expected end.

1. **District.** The address's district is found once: by Enea's search, the
   district whose planned outages name the locality, or else its commune;
   failing that, the district whose failures name it. Until then a repair
   says it is not known yet whether Enea serves the address, and the search
   is repeated, every 30 minutes at first and then less often, up to every 6
   hours.
2. **Updates.** Every 5 minutes the district's planned outages and failures
   are downloaded, a few kilobytes, shared by all addresses in it.
3. **Matching.** Each outage's text is searched for the locality, street and
   house number, as TAURON's. A failure starts, as far as the integration
   knows, when it was first seen, and lasts until Enea marks it removed.

## Stoen Operator

Stoen serves the capital only. Its outage portal reads a public API, as the
integration does: the planned outages with their streets and the houses on
each (`4 - 10A, 15`), and the failures on low- and high-voltage lines, listed
house by house and outlined on the map.

1. **Setup.** Nothing is sent to Stoen; an address in Warsaw, by its TERYT
   code, is suggested as Stoen's.
2. **Updates.** Every 5 minutes all of Stoen's outages are downloaded, a few
   kilobytes, shared by all addresses.
3. **Matching.** The street and the house number are compared with what is
   listed. A failure whose outline covers the address point but whose houses
   do not name it is *uncertain*.

## Reporting

Matching outages become entity states, calendar events and events; their
start and end move the states exactly on time. Where an operator's wording
cannot be interpreted reliably, the outage is reported as
[*uncertain*](entities.md#how-close-is-an-outage) rather than ignored: a
false alarm is better than a missed outage.

Every day a [check](https://github.com/maciejparol/ha-poland-power-outages/actions/workflows/live-check.yml)
asks each operator's service whether it still answers as expected, and opens
an issue when one does not.

## Known limitations

- **Unofficial sources.** The outage lists are not documented APIs. They can
  change or start rejecting requests; a repair then says so.
- **TAURON, Energa and Enea write places as text.** Where TAURON does not
  list the house, and always at Energa and Enea, an outage is found in its
  text. House numbers are free text at PGE too. Unusual wording is reported
  as *uncertain* rather than skipped, which can mean an occasional false
  alarm; a missed outage is worth an issue with the operator's exact text.
- **Failures arrive late.** An operator lists a failure once it has been
  reported, and its expected end is an estimate that may move. Enea gives no
  start: a failure starts when the integration first sees it.
- **PGE's region is learned.** It needs at least one outage published in the
  same county. Until then PGE's national list is checked every 30 minutes at
  first, then less often, up to every 6 hours, so the first outage there may
  be reported late.
- **No power, no Home Assistant.** Failure news at your own address only
  reaches you if Home Assistant and its internet connection run on a UPS.
- **Polish addresses only**, as the geocoder covers Poland.
