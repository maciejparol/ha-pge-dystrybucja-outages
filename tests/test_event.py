"""Tests for outage news delivered through the event entity."""

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.pge_dystrybucja_outages.models import Outage

from .conftest import get_state

EVENT = "event.pino_guowo_33_outage_updates"


def planned(outage_id: int = 900001, **changes: Any) -> Outage:  # noqa: ANN401
    return Outage.from_api(
        {
            "id": outage_id,
            "type": 2,
            "regionIdentifier": "21",
            "regionName": "Trynina-Steno",
            "description": "Pino Guowo",
            "startAt": "2026-12-05 08:00:00",
            "stopAt": "2026-12-05 14:00:00",
            "addresses": [
                {
                    "numbers": "30-40",
                    "teryt": {
                        "cityName": "Pino Guowo",
                        "citySym": "9000625",
                        "communeCode": "903405",
                    },
                }
            ],
        }
        | changes
    )


async def poll(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.tick(timedelta(minutes=5))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


def last_event(hass: HomeAssistant) -> dict[str, Any]:
    return dict(get_state(hass, EVENT).attributes)


async def test_first_download_is_a_baseline(
    hass: HomeAssistant, loaded_entry: MockConfigEntry
) -> None:
    assert get_state(hass, EVENT).state == "unknown"


async def test_lifecycle(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    feed_outages: list[Outage],
) -> None:
    feed_outages.append(planned())
    await poll(hass, freezer)
    event = last_event(hass)
    assert event["event_type"] == "planned_outage_announced"
    assert event["outage_id"] == 900001
    assert event["proximity"] == "address"
    assert event["start"] == "2026-12-05T08:00:00+01:00"

    feed_outages[-1] = planned(
        startAt="2026-12-06 08:00:00", stopAt="2026-12-06 12:00:00"
    )
    await poll(hass, freezer)
    event = last_event(hass)
    assert event["event_type"] == "outage_rescheduled"
    assert event["start"] == "2026-12-06T08:00:00+01:00"
    assert event["previous_start"] == "2026-12-05T08:00:00+01:00"

    feed_outages[-1] = planned(
        startAt="2026-12-06 08:00:00", stopAt="2026-12-06 12:00:00", revoked=True
    )
    await poll(hass, freezer)
    assert last_event(hass)["event_type"] == "outage_revoked"

    # The failure disappears before its expected end at 09:00.
    feed_outages[:] = [o for o in feed_outages if o.id != 641927]
    await poll(hass, freezer)
    event = last_event(hass)
    assert event["event_type"] == "outage_cleared"
    assert event["kind"] == "failure"
    assert get_state(hass, "binary_sensor.pino_guowo_33_power_outage").state == "off"


async def test_failure_reported(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    feed_outages: list[Outage],
) -> None:
    feed_outages.append(
        planned(900002, type=1, startAt="2026-11-30 08:33:00", stopAt=None)
    )
    await poll(hass, freezer)
    event = last_event(hass)
    assert event["event_type"] == "failure_reported"
    assert event["end"] is None


async def test_every_change_is_its_own_event(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    feed_outages: list[Outage],
) -> None:
    seen: list[int] = []

    # A callback runs in the event loop, in order; a plain function would run
    # in the executor, where the two appends can swap.
    @callback
    def record(event: Event[EventStateChangedData]) -> None:
        state = event.data["new_state"]
        if event.data["entity_id"] == EVENT and state is not None:
            seen.append(state.attributes["outage_id"])

    unsubscribe = hass.bus.async_listen(EVENT_STATE_CHANGED, record)
    feed_outages.extend([planned(900003), planned(900004)])
    await poll(hass, freezer)
    unsubscribe()
    assert seen == [900003, 900004]


async def test_no_repeats_after_restart(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    feed_outages: list[Outage],
) -> None:
    feed_outages.append(planned())
    await poll(hass, freezer)
    assert last_event(hass)["event_type"] == "planned_outage_announced"
    fired_at = get_state(hass, EVENT).state

    assert await hass.config_entries.async_reload(loaded_entry.entry_id)
    await hass.async_block_till_done()
    assert get_state(hass, EVENT).state == fired_at


async def test_changed_preferences_start_a_new_baseline(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    loaded_entry: MockConfigEntry,
    feed_outages: list[Outage],
) -> None:
    hass.config_entries.async_update_entry(
        loaded_entry, options=loaded_entry.options | {"scope": "commune"}
    )
    await hass.config_entries.async_reload(loaded_entry.entry_id)
    await hass.async_block_till_done()
    # Outages elsewhere in the commune are now reported, but they are not news.
    assert get_state(hass, EVENT).state == "unknown"
