# Prywatność

Integracja działa w całości w Twoim Home Assistancie: nie ma konta ani
własnego serwera. Co wysyła i do kogo:

| Usługa | Co dostaje | Kiedy |
| --- | --- | --- |
| Geokoder GUGiK | Adres w takiej postaci, w jakiej go wpisałeś. | Raz, podczas konfiguracji. |
| Ewidencja gruntów GUGiK (ULDK) | Współrzędne domu, żeby znaleźć działkę pod nim; dla działki bez adresu jej obręb i numer, a jej środek w geokoderze, żeby ustalić miejscowość. | Raz, podczas konfiguracji. |
| PGE Dystrybucja | Nazwę miejscowości i jej kod TERYT, żeby podpowiedzieć operatora. Potem tylko numer rejonu dystrybucji, nigdy adres. | Konfiguracja; co 5 minut. |
| TAURON Dystrybucja | Kody TERYT miejscowości i ulicy, a raz także numer domu, żeby poznać identyfikator domu w TAURON-ie. Potem tylko gminę. | Konfiguracja; co 5 minut. |
| Energa Operator | Nic o adresie: cała lista jest pobierana i czytana w Home Assistancie. | Co 5 minut. |
| Enea Operator | Nazwę miejscowości, żeby podpowiedzieć operatora, a nazwy miejscowości i gminy, dopóki rejon adresu nie jest znany. Potem tylko rejon. | Konfiguracja; co 5 minut. |
| Stoen Operator | Nic o adresie: cała lista jest pobierana i czytana w Home Assistancie. | Co 5 minut. |

Link w karcie do mapy Stoen otwiera ją w miejscu adresu, w Twojej
przeglądarce, tylko gdy go klikniesz.

Diagnostyka ukrywa adres, jego współrzędne, działkę i nazwę wpisu, więc
można ją dołączyć do issue bez zmian.
