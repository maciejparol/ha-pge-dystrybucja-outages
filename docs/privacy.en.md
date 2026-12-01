# Privacy

The integration runs entirely in your Home Assistant: there is no account
and no server of its own. What it sends, and to whom:

| Service | What it receives | When |
| --- | --- | --- |
| GUGiK geocoder | The address as you typed it. | Once, during setup. |
| GUGiK land register (ULDK) | The coordinates of the house, to find the plot under it; for a plot without an address, its precinct and number, and its centre in the geocoder, to find its locality. | Once, during setup. |
| PGE Dystrybucja | The locality's name and TERYT code, to suggest the operator. Afterwards only the number of the distribution region, never the address. | Setup; every 5 minutes. |
| TAURON Dystrybucja | The TERYT codes of the locality and street, and, once, the house number, to find TAURON's id of the house. Afterwards only the commune. | Setup; every 5 minutes. |
| Energa Operator | Nothing about the address: its whole list is downloaded and read in Home Assistant. | Every 5 minutes. |
| Enea Operator | The locality's name, to suggest the operator, and the locality's and commune's names until the address's district is known. Afterwards only the district. | Setup; every 5 minutes. |
| Stoen Operator | Nothing about the address: its whole list is downloaded and read in Home Assistant. | Every 5 minutes. |

The card's link to Stoen's map opens it at the address point, in your
browser, only when you click it.

Diagnostics redact the address, its coordinates, its plot and the entry
title, so they can be attached to an issue as they are.
