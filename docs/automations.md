# Gotowe automatyzacje

Każda automatyzacja poniżej jest kompletna: skopiuj ją, a potem w
**Ustawienia → Automatyzacje i sceny → Utwórz automatyzację → Utwórz nową
automatyzację → ⋮ → Edytuj w YAML** wklej ją w miejsce tego, co tam jest,
i zapisz.

Podmień identyfikatory encji na swoje: przykłady obserwują adres nazwany
*Dom* w Home Assistancie po polsku, a po angielsku identyfikatory są inne,
co pokazuje sekcja [Identyfikatory encji](entities.md#identyfikatory-encji).
`notify.mobile_app_telefon` to aplikacja Home Assistant na telefonie
nazwanym *telefon*.

!!! tip "Chodzi tylko o powiadomienia?"

    [Blueprint z powiadomieniami](notifications.md) obsługuje każdy rodzaj
    nowości, dla każdego adresu, po polsku albo po angielsku, bez pisania
    YAML.

## Powiadomienie o awarii z przewidywanym powrotem prądu

Dla każdego obserwowanego adresu, także dodanego później.

```yaml
alias: Powiadomienie o awarii prądu
triggers:
  - trigger: event
    event_type: poland_power_outages_event
    event_data:
      event_type: failure_reported
actions:
  - action: notify.mobile_app_telefon
    data:
      title: "Awaria prądu – {{ trigger.event.data.location }}"
      message: >-
        {% set end = trigger.event.data.end %}
        Prąd ma wrócić {{ (end | as_datetime | as_local).strftime('%d.%m o %H:%M')
        if end else 'w nieznanym czasie' }}.
```

## Wyłączenie serwera przed planowanym wyłączeniem prądu

NAS, domowy serwer albo komputer, 15 minut przed początkiem wyłączenia.

```yaml
alias: Wyłącz NAS przed wyłączeniem prądu
triggers:
  - trigger: calendar
    event: start
    entity_id: calendar.dom_wylaczenia
    offset: "-00:15:00"
actions:
  - action: button.press
    target:
      entity_id: button.nas_shutdown
```

!!! note "Które wyłączenia widzi wyzwalacz kalendarzowy"

    W kalendarzu jest każde zgłoszone wyłączenie: także niepewne, a jeśli
    *Zgłaszaj wyłączenia dla* obejmuje więcej niż *ten adres*, także te
    w pobliżu. Żeby reagować tylko na wyłączenia pod adresem, dodaj ten
    warunek:

    ```yaml
    conditions:
      - condition: template
        value_template: >-
          {{ state_attr('sensor.dom_nastepne_planowane_wylaczenie', 'proximity')
             in ['address', 'street', 'locality'] }}
    ```

    Przy włączonej opcji *Pokazuj odwołane wyłączenia w kalendarzu* odwołane
    wyłączenia też są w kalendarzu i też uruchamiają wyzwalacze
    kalendarzowe.

## Wyłączenie urządzenia przed wyłączeniem prądu i włączenie po nim

Pompa ciepła, pompa basenowa albo bojler: wyłączenie 5 minut przed
planowanym wyłączeniem prądu i włączenie 5 minut po powrocie prądu, także
gdy wyłączenie skończy się wcześniej, niż zapowiedziano.

```yaml
alias: Pompa ciepła a wyłączenia prądu
triggers:
  - trigger: calendar
    event: start
    entity_id: calendar.dom_wylaczenia
    offset: "-00:05:00"
    id: przed
  - trigger: state
    entity_id: binary_sensor.dom_wylaczenie_pradu
    from: "on"
    to: "off"
    for: "00:05:00"
    id: po
actions:
  - if:
      - condition: trigger
        id: przed
    then:
      - action: switch.turn_off
        target:
          entity_id: switch.pompa_ciepla
    else:
      - action: switch.turn_on
        target:
          entity_id: switch.pompa_ciepla
```

## Ładowanie przed planowanym wyłączeniem

Zaczyna ładować samochód, stację zasilania albo laptopa, gdy przychodzi
przypomnienie, domyślnie 12 godzin przed wyłączeniem; czas przypomnienia to
[opcja](configuration.md#opcje) adresu.

```yaml
alias: Naładuj samochód przed wyłączeniem prądu
triggers:
  - trigger: state
    entity_id: event.dom_zmiany_w_wylaczeniach
    not_from: [unknown, unavailable]
conditions:
  - condition: state
    entity_id: event.dom_zmiany_w_wylaczeniach
    attribute: event_type
    state: planned_outage_reminder
actions:
  - action: switch.turn_on
    target:
      entity_id: switch.ladowarka_samochodu
```

## Nie uruchamiaj urządzenia tuż przed wyłączeniem

Dodaj te warunki do automatyzacji, która uruchamia zmywarkę, pralkę albo
długi program w nocy: zadziała ona tylko wtedy, gdy nie trwa żadne
wyłączenie i żadne nie jest zaplanowane na najbliższe 3 godziny.

```yaml
conditions:
  - condition: state
    entity_id: binary_sensor.dom_wylaczenie_pradu
    state: "off"
  - condition: template
    value_template: >-
      {% set next = states('sensor.dom_nastepne_planowane_wylaczenie') | as_datetime %}
      {{ next is none or next > now() + timedelta(hours=3) }}
```

## Sprawdź zamrażarkę po długiej awarii

Na działce albo w domu rodziców: gdy prąd wraca po awarii dłuższej niż
4 godziny.

```yaml
alias: Sprawdź zamrażarkę po długiej awarii
triggers:
  - trigger: state
    entity_id: binary_sensor.dzialka_awaria
    from: "on"
    to: "off"
conditions:
  - condition: template
    value_template: "{{ now() - trigger.from_state.last_changed > timedelta(hours=4) }}"
actions:
  - action: notify.mobile_app_telefon
    data:
      title: Prąd na działce wrócił
      message: >-
        Awaria trwała
        {{ ((now() - trigger.from_state.last_changed).total_seconds() / 3600) | round(1) }} h.
        Sprawdź zamrażarkę.
```

## Poranna wiadomość w dniu wyłączenia

O 7:00, tylko w dni, w które pod adresem jest planowane wyłączenie.

```yaml
alias: Dziś wyłączenie prądu
triggers:
  - trigger: time
    at: "07:00:00"
conditions:
  - condition: template
    value_template: >-
      {% set start = states('sensor.dom_nastepne_planowane_wylaczenie') | as_datetime %}
      {{ start is not none and (start | as_local).date() == now().date() }}
actions:
  - action: notify.mobile_app_telefon
    data:
      title: Dziś w domu nie będzie prądu
      message: >-
        {% set start = states('sensor.dom_nastepne_planowane_wylaczenie') | as_datetime | as_local %}
        {% set end = state_attr('sensor.dom_nastepne_planowane_wylaczenie', 'end') %}
        Od {{ start.strftime('%H:%M') }}{{ ' do ' ~ (end | as_datetime | as_local).strftime('%H:%M') if end else '' }}.
```

## Kopiowanie planowanych wyłączeń do kalendarza rodziny

Dodaje każde nowo ogłoszone planowane wyłączenie do innego kalendarza, np.
kalendarza Google, który dzieli rodzina. Późniejsza zmiana terminu albo
odwołanie nie są tam kopiowane; kalendarz integracji zawsze pokazuje stan
bieżący.

```yaml
alias: Kopiuj planowane wyłączenia do kalendarza rodziny
triggers:
  - trigger: event
    event_type: poland_power_outages_event
    event_data:
      event_type: planned_outage_announced
actions:
  - action: calendar.create_event
    target:
      entity_id: calendar.rodzina
    data:
      summary: "Wyłączenie prądu – {{ trigger.event.data.location }}"
      description: "{{ trigger.event.data.description or '' }}"
      start_date_time: "{{ trigger.event.data.start }}"
      end_date_time: "{{ trigger.event.data.end }}"
```

## Lampka, która pokazuje awarię pod innym adresem

Lampka w przedpokoju świeci na czerwono, gdy w domu rodziców nie ma prądu,
i gaśnie, gdy prąd wróci.

```yaml
alias: Lampka pokazuje awarię u rodziców
triggers:
  - trigger: state
    entity_id: binary_sensor.rodzice_awaria
    to: ["on", "off"]
actions:
  - if:
      - condition: state
        entity_id: binary_sensor.rodzice_awaria
        state: "on"
    then:
      - action: light.turn_on
        target:
          entity_id: light.przedpokoj
        data:
          color_name: red
          brightness_pct: 40
    else:
      - action: light.turn_off
        target:
          entity_id: light.przedpokoj
```

## Podziel się swoją

Masz automatyzację, która przyda się innym? Pokaż ją w
[Show and tell](https://github.com/maciejparol/ha-poland-power-outages/discussions/categories/show-and-tell).
