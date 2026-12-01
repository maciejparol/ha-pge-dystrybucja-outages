# Dashboard and card

## Ready-made dashboard

**Settings → Dashboards → Add dashboard → Power Outages Poland** (under
*Custom*). It shows every watched address and a shared calendar, and updates
itself when addresses are added or renamed.

![The ready-made dashboard](images/dashboard-light.png#only-light)
![The ready-made dashboard](images/dashboard-dark.png#only-dark)

## Card

The card comes with the integration: there is no resource to add. Pick
**Power Outages Poland** in the card picker, or:

```yaml
type: custom:poland-power-outages-card
device_id: 0123456789abcdef0123456789abcdef  # the address, picked in the editor
```

| Option | Default | |
| --- | --- | --- |
| `device_id` | | The address. |
| `title` | the address | Title above the status. |
| `max_items` | `5` | Outages listed below the status. |
| `show_addresses` | `false` | List the localities, streets and houses each outage covers, or its text where the operator lists none. |

<div class="grid" markdown>

![Card during a power failure, dark theme](images/card-failure-dark.png){ width="400" }
![Card with planned outages, light theme](images/card-planned-light.png){ width="400" }

</div>

Clicking the status opens the history of the *Power outage* sensor. The
footer names the operator and its area of the address (a region of PGE
Dystrybucja or Enea Operator, a commune of the others), and links to the
operator's outages page: TAURON's opens with the locality filled in, Enea's
with the district and Stoen's map at the address; PGE's page takes no
address.

The card follows your theme, language, time zone and 12/24-hour setting.
Each outage carries a label saying
[how close it is](entities.md#how-close-is-an-outage) to the address.
