# Ready-made automations

Each automation below is complete: copy it, then in **Settings → Automations
& scenes → Create automation → Create new automation → ⋮ → Edit in YAML**
paste it in place of what is there, and save.

Replace the entity ids with yours: the examples watch an address named
*Home*, and Polish entity ids differ, as
[Entity ids](entities.md#entity-ids) shows. `notify.mobile_app_phone` is the
Home Assistant app on a phone named *phone*.

!!! tip "Notifications only?"

    The [notifications blueprint](notifications.md) covers every kind of
    news, for every address, in Polish or English, without any YAML.

## Notify about a failure, with the expected end

For every watched address, including those added later.

```yaml
alias: Power failure notification
triggers:
  - trigger: event
    event_type: poland_power_outages_event
    event_data:
      event_type: failure_reported
actions:
  - action: notify.mobile_app_phone
    data:
      title: "Power failure – {{ trigger.event.data.location }}"
      message: >-
        {% set end = trigger.event.data.end %}
        Power expected back {{ (end | as_datetime | as_local).strftime('%d.%m %H:%M')
        if end else 'at an unknown time' }}.
```

## Shut a server down before a planned outage

A NAS, a home server or a computer, 15 minutes before the outage starts.

```yaml
alias: Shut the NAS down before a power outage
triggers:
  - trigger: calendar
    event: start
    entity_id: calendar.home_outages
    offset: "-00:15:00"
actions:
  - action: button.press
    target:
      entity_id: button.nas_shutdown
```

!!! note "Which outages a calendar trigger sees"

    The calendar holds every reported outage: uncertain ones and, if
    *Report outages at* is wider than *this address*, those nearby too. To
    act only on outages at the address, add this condition:

    ```yaml
    conditions:
      - condition: template
        value_template: >-
          {{ state_attr('sensor.home_next_planned_outage', 'proximity')
             in ['address', 'street', 'locality'] }}
    ```

    With *Show cancelled outages in the calendar* on, cancelled outages are
    in the calendar too, and start calendar triggers.

## Turn a device off before an outage and back on after

A heat pump, a pool pump or a water heater: off 5 minutes before a planned
outage, on again 5 minutes after power comes back, also when an outage ends
earlier than announced.

```yaml
alias: Heat pump around power outages
triggers:
  - trigger: calendar
    event: start
    entity_id: calendar.home_outages
    offset: "-00:05:00"
    id: before
  - trigger: state
    entity_id: binary_sensor.home_power_outage
    from: "on"
    to: "off"
    for: "00:05:00"
    id: after
actions:
  - if:
      - condition: trigger
        id: before
    then:
      - action: switch.turn_off
        target:
          entity_id: switch.heat_pump
    else:
      - action: switch.turn_on
        target:
          entity_id: switch.heat_pump
```

## Charge before a planned outage

Starts charging a car, a power station or a laptop when the reminder comes,
12 hours before the outage by default; the reminder time is an
[option](configuration.md#options) of the address.

```yaml
alias: Charge the car before a power outage
triggers:
  - trigger: state
    entity_id: event.home_outage_updates
    not_from: [unknown, unavailable]
conditions:
  - condition: state
    entity_id: event.home_outage_updates
    attribute: event_type
    state: planned_outage_reminder
actions:
  - action: switch.turn_on
    target:
      entity_id: switch.car_charger
```

## Do not start an appliance just before an outage

Add these conditions to the automation that starts a dishwasher, a washing
machine or a long program at night: it then runs only when no outage is in
progress and none is planned for the next 3 hours.

```yaml
conditions:
  - condition: state
    entity_id: binary_sensor.home_power_outage
    state: "off"
  - condition: template
    value_template: >-
      {% set next = states('sensor.home_next_planned_outage') | as_datetime %}
      {{ next is none or next > now() + timedelta(hours=3) }}
```

## Check the freezer after a long failure

At a holiday cottage or your parents' house: when power comes back after a
failure of more than 4 hours.

```yaml
alias: Check the freezer after a long power failure
triggers:
  - trigger: state
    entity_id: binary_sensor.cottage_power_failure
    from: "on"
    to: "off"
conditions:
  - condition: template
    value_template: "{{ now() - trigger.from_state.last_changed > timedelta(hours=4) }}"
actions:
  - action: notify.mobile_app_phone
    data:
      title: Power is back at the cottage
      message: >-
        The failure lasted
        {{ ((now() - trigger.from_state.last_changed).total_seconds() / 3600) | round(1) }} h.
        Check the freezer.
```

## A morning message on the day of an outage

At 7:00, only on days with a planned outage at the address.

```yaml
alias: Power outage today
triggers:
  - trigger: time
    at: "07:00:00"
conditions:
  - condition: template
    value_template: >-
      {% set start = states('sensor.home_next_planned_outage') | as_datetime %}
      {{ start is not none and (start | as_local).date() == now().date() }}
actions:
  - action: notify.mobile_app_phone
    data:
      title: Power outage at home today
      message: >-
        {% set start = states('sensor.home_next_planned_outage') | as_datetime | as_local %}
        {% set end = state_attr('sensor.home_next_planned_outage', 'end') %}
        From {{ start.strftime('%H:%M') }}{{ ' to ' ~ (end | as_datetime | as_local).strftime('%H:%M') if end else '' }}.
```

## Copy planned outages to a family calendar

Adds every newly announced planned outage to another calendar, such as a
Google calendar the family shares. A later change or cancellation is not
copied there; the integration's own calendar always shows the current state.

```yaml
alias: Copy planned outages to the family calendar
triggers:
  - trigger: event
    event_type: poland_power_outages_event
    event_data:
      event_type: planned_outage_announced
actions:
  - action: calendar.create_event
    target:
      entity_id: calendar.family
    data:
      summary: "Power outage – {{ trigger.event.data.location }}"
      description: "{{ trigger.event.data.description or '' }}"
      start_date_time: "{{ trigger.event.data.start }}"
      end_date_time: "{{ trigger.event.data.end }}"
```

## A lamp that shows a failure at another address

A lamp in the hall turns red while there is no power at your parents' house,
and goes off when it is back.

```yaml
alias: Lamp shows a power failure at my parents'
triggers:
  - trigger: state
    entity_id: binary_sensor.parents_power_failure
    to: ["on", "off"]
actions:
  - if:
      - condition: state
        entity_id: binary_sensor.parents_power_failure
        state: "on"
    then:
      - action: light.turn_on
        target:
          entity_id: light.hall
        data:
          color_name: red
          brightness_pct: 40
    else:
      - action: light.turn_off
        target:
          entity_id: light.hall
```

## Share yours

Have an automation others could use? Post it in
[Show and tell](https://github.com/maciejparol/ha-poland-power-outages/discussions/categories/show-and-tell).
