# FAQ

## Setup

??? question "Which operator delivers my electricity?"

    The one named on the electricity bill as the distribution system operator
    (*operator systemu dystrybucyjnego*, OSD). It is not always the company
    that sells you electricity: with a seller of your choice, the bill names
    both. During setup, an operator that confirms it serves the address is
    already selected; [Operators](operators.md) shows their areas.

??? question "Can I watch an allotment or a building site without an address?"

    Yes: enter the precinct and the plot number, such as
    `Nowa Wieś, dz. 24/35`, or the plot's identifier from
    [Geoportal](https://mapy.geoportal.gov.pl/). See
    [A plot without an address](configuration.md#a-plot-without-an-address).

??? question "I live in a block of flats. What do I enter?"

    The building's address: the flat number, as in `104 m. 5` or `104/5`, is
    left out, as operators list buildings, not flats.

??? question "How do I watch several places?"

    Add the integration again for each of them: every address is a device of
    its own, and may be served by a different operator.

## Outages

??? question "The operator lists an outage for my address, but Home Assistant does not."

    Download the diagnostics (**Settings → Devices & services → Power Outages
    Poland → ⋮ → Download diagnostics**; the address is redacted) and
    [open an issue](https://github.com/maciejparol/ha-poland-power-outages/issues/new/choose)
    with it and the operator's exact wording of the affected houses. House
    number lists are free text, and every new phrasing found in the wild
    becomes a test case.

??? question "What does *Possibly this address* mean?"

    The operator describes the affected houses in a way the integration
    cannot interpret for sure: in words, such as *"odbiorcy zasilani ze
    stacji…"*, by numbers without a street, or by plots other than the one
    under the house. Such an outage is reported as *uncertain* rather than
    ignored. *Report uncertain outages* in the
    [options](configuration.md#options) turns them off.

??? question "Outages from the next street show up too."

    *Report outages at* in the [options](configuration.md#options) is wider
    than *this address*. Each outage's label on the card, and `proximity` in
    automations, says [how close it is](entities.md#how-close-is-an-outage).

??? question "An outage was already listed when I added the address, and I got no notification."

    Outages known when an address is added are shown in its entities and
    calendar, but fire no events, so that adding an address does not set off
    a burst of notifications. The reminder before a planned outage still
    comes, unless its time had already passed when the address was added.

??? question "How often is it updated?"

    Every 5 minutes. States change at the minute an outage starts or ends,
    independently of the downloads.

??? question "What happens during a failure at my own address?"

    Home Assistant loses power too, unless it runs on a UPS with a working
    internet connection. Failure news is most useful for other addresses,
    when you are away, or with a UPS. Operators publish a failure once it has
    been reported to them, so it appears with some delay.

??? question "Why are calendar events in another language than the dashboard?"

    Calendar event titles are written by Home Assistant itself, in its system
    language (**Settings → System → General**), while the dashboard follows
    each user's language.

## Repairs

??? question "A repair says \"No … outages near …\"."

    PGE Dystrybucja, Energa Operator and Enea Operator do not say which
    addresses they serve, so the integration learns it from outages
    published near the address: PGE's region from its county, Energa's
    county, and Enea's district from its locality or commune. Until there is
    one, the integration keeps checking and the message stays; it disappears
    by itself once the area is known.

    If the address is outside the operator's area, nothing will ever be
    reported for it: reconfigure the address (**⋮ → Reconfigure**) and
    choose the operator named on the electricity bill.

??? question "A repair says an operator \"does not serve …\"."

    The operator's service says the address is outside its area, so nothing
    will be reported for it. Reconfigure the address (**⋮ → Reconfigure**)
    and choose the operator named on the electricity bill as the
    distribution system operator (OSD).

??? question "A repair says an operator \"blocks the outage list\"."

    The operator's server refused the request, most likely through its bot
    protection. Entities stay unavailable until it serves the list again, and
    the message then disappears. If it persists, check for an update of the
    integration.

## Help

??? question "Where can I ask a question?"

    In [Discussions](https://github.com/maciejparol/ha-poland-power-outages/discussions).
    Issues are for bugs and missed outages.

??? question "How do I report a security vulnerability?"

    Privately, through
    [GitHub's form](https://github.com/maciejparol/ha-poland-power-outages/security/advisories/new),
    as the [security policy](https://github.com/maciejparol/ha-poland-power-outages/blob/main/SECURITY.md)
    explains.
