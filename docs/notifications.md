# Blueprint z powiadomieniami

[![Otwórz swój Home Assistant i okno importu blueprintu.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fmaciejparol%2Fha-poland-power-outages%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fpoland_power_outages%2Foutage_notifications.yaml)

Blueprint wysyła na telefon z aplikacją Home Assistant powiadomienia
o każdym rodzaju nowości i przed planowanymi wyłączeniami, dla każdego
obserwowanego adresu, także dodanego później, albo tylko dla wybranych.

## Konfiguracja

1. Zaimportuj go przyciskiem powyżej albo w **Ustawienia → Automatyzacje
   i sceny → Blueprinty → Importuj blueprint**, podając adres
   `https://github.com/maciejparol/ha-poland-power-outages/blob/main/blueprints/automation/poland_power_outages/outage_notifications.yaml`.
2. **Utwórz automatyzację** z *Power Outages Poland – outage notifications*
   i uzupełnij:

| Pole | |
| --- | --- |
| Addresses | Adresy, o których mają przychodzić powiadomienia; puste oznacza wszystkie, także dodane później. |
| Phone | Telefon albo tablet z aplikacją Home Assistant. |
| Also in Home Assistant | Pokazuj te same powiadomienia także w powiadomieniach Home Assistanta, w pasku bocznym, aż do odrzucenia; domyślnie wyłączone. |
| Language | Wiadomości po polsku albo po angielsku. |
| Notify about | Rodzaje nowości: ogłoszenia, awarie, zmiany terminu, odwołania, zakończenia, przypomnienia. |

Z jakim wyprzedzeniem przypominać o planowanym wyłączeniu, ustawiasz
w [opcjach](configuration.md#opcje) każdego adresu, domyślnie 12 godzin.

## Co wysyła

> **Awaria zasilania – Dom**<br>
> Przewidywany powrót prądu: 14:00.
>
> **Zmiana terminu wyłączenia – Dom**<br>
> 05.12 08:00–13:00 (było 04.12 08:00).
>
> **Przypomnienie o wyłączeniu prądu – Dom**<br>
> 05.12 08:00–13:00. Zaczyna się za 12 h.

Awarie są wysyłane jako powiadomienia pilne, które przechodzą przez tryby
skupienia w iOS i przychodzą z wysokim priorytetem na Androidzie.
Powiadomienia o tym samym wyłączeniu zastępują się nawzajem, zamiast się
piętrzyć, na telefonie i w Home Assistancie.

## Aktualizacja z wcześniejszej wersji

Wersja 0.2 blueprintu nasłuchuje zdarzenia na magistrali, a nie encji
jednego adresu. Automatyzację utworzoną z wcześniejszej wersji trzeba po
ponownym imporcie utworzyć od nowa: nie ma już jej pól *Outage updates*,
*Next planned outage* i *Reminder*.

Do wszystkiego, czego blueprint nie robi, są
[gotowe automatyzacje](automations.md).
