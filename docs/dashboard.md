# Dashboard i karta

## Gotowy dashboard

**Ustawienia → Dashboardy → Dodaj dashboard → Power Outages Poland**
(w sekcji *Custom*). Pokazuje każdy obserwowany adres i wspólny kalendarz,
a sam się aktualizuje, gdy dodasz adres albo zmienisz jego nazwę.

![Gotowy dashboard](images/dashboard-light.png#only-light)
![Gotowy dashboard](images/dashboard-dark.png#only-dark)

## Karta

Karta jest częścią integracji: nie trzeba dodawać żadnego zasobu. Wybierz
**Power Outages Poland** z listy kart albo wpisz:

```yaml
type: custom:poland-power-outages-card
device_id: 0123456789abcdef0123456789abcdef  # adres, wybierany w edytorze
```

| Opcja | Domyślnie | |
| --- | --- | --- |
| `device_id` | | Adres. |
| `title` | nazwa adresu | Tytuł nad stanem. |
| `max_items` | `5` | Ile wyłączeń pokazać pod stanem. |
| `show_addresses` | `false` | Pokazuj miejscowości, ulice i domy, których dotyczy każde wyłączenie, albo jego tekst, gdy operator ich nie wymienia. |

<div class="grid" markdown>

![Karta podczas awarii](images/card-failure-pl.png){ width="400" }
![Karta z planowanymi wyłączeniami](images/card-planned-pl.png){ width="400" }

</div>

Kliknięcie stanu otwiera historię sensora *Wyłączenie prądu*. Stopka podaje
operatora i jego obszar, do którego należy adres (rejon PGE Dystrybucja
albo Enea Operator, gminę u pozostałych), i prowadzi do strony wyłączeń
operatora: TAURON-a z wpisaną miejscowością, Enei z rejonem i mapy Stoen
w miejscu adresu; strona PGE nie przyjmuje adresu.

Karta dostosowuje się do Twojego motywu, języka, strefy czasowej i formatu
godziny (12/24). Każde wyłączenie ma etykietę, która mówi,
[jak blisko](entities.md#jak-blisko-jest-wyłączenie) adresu jest.
