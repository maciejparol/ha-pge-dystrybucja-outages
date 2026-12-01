# Operatorzy i jak to działa

Prąd w Polsce dostarcza pięciu dużych operatorów systemów dystrybucyjnych,
każdy na swoim obszarze, i każdy publikuje wyłączenia po swojemu.
Integracja czyta je po kolei:

| Operator | Obszar |
| --- | --- |
| PGE Dystrybucja | wschodnia i centralna Polska, część Warszawy |
| TAURON Dystrybucja | południowa Polska |
| Energa Operator | północna i centralna Polska |
| Enea Operator | zachodnia Polska |
| Stoen Operator | Warszawa |

Twój operator jest wymieniony na rachunku za prąd. Małe lokalne spółki
dystrybucyjne, np. na terenach przemysłowych czy kolejowe, nie publikują
list wyłączeń i nie są obsługiwane.

Każdy adres jest najpierw, raz, podczas konfiguracji, wyszukiwany
w publicznym geokoderze [GUGiK](https://www.geoportal.gov.pl/), który podaje
jego kody [TERYT](https://eteryt.stat.gov.pl/), i w usłudze ewidencji
gruntów GUGiK, która podaje działkę pod domem. Żadna z tych usług nie jest
pytana ponownie.

## PGE Dystrybucja

PGE Dystrybucja publikuje wyłączenia, planowane i nieplanowane, jako
publiczną listę za [swoimi stronami o wyłączeniach](https://pgedystrybucja.pl/wylaczenia/planowane-wylaczenia).
Każdy wpis podaje miejscowości i ulice z ich kodami TERYT, a domy jako
zwykły tekst: `33, 33b, 34`, `od nr 1 do 27`,
`2-34 parzyste 1-15 nieparzyste`, `K/520`…

1. **Rejon.** Integracja ustala, który rejon dystrybucji PGE obsługuje adres,
   na podstawie wyłączeń opublikowanych w okolicy, zapamiętuje go i codziennie
   sprawdza.
2. **Aktualizacje.** Co 5 minut pobiera listę tego rejonu (kilkadziesiąt
   kilobajtów) i dopasowuje każdy wpis do adresu: miejscowość i ulicę po
   kodzie, a numer domu lub działkę pod domem po liście PGE.

## TAURON Dystrybucja

Usługa wyłączeń TAURON Dystrybucja zna każdą miejscowość i ulicę po kodach
TERYT, a gdy wie, których domów dotyczy wyłączenie, wymienia je. Same miejsca
są jednak pisane ręcznie, w każdym regionie inaczej:
`Gliwice: Okrzei 6, 6 A`, `Opole ul. Krapkowicka 15-19 i 14-18a`, wsie
z samymi numerami, przysiółki, działki.

1. **Konfiguracja.** Adres jest wyszukiwany w rejestrze TAURON-u po kodach
   TERYT, a raz także po numerze domu, żeby poznać identyfikator domu
   w TAURON-ie. Jeśli TAURON stwierdzi, że nie obsługuje adresu, pojawi się
   o tym komunikat w sekcji Naprawy.
2. **Aktualizacje.** Co 5 minut pobierane są wyłączenia gminy adresu,
   wspólnie dla wszystkich adresów w niej.
3. **Dopasowanie.** Wyłączenie, które wymienia dom, dotyczy adresu. W tekście
   każdego innego wyszukiwana jest miejscowość, potem ulica w części tekstu
   o tej miejscowości, a potem numer domu po nazwie ulicy. Działka pod domem
   liczy się jak dom; inne działki, osiedla, przysiółki i opisy słowne dają
   wynik *niepewny*.

## Energa Operator

Energa publikuje wszystkie wyłączenia ze swojego obszaru na jednej liście,
z kodem TERYT powiatu i nazwą gminy, a miejsca jako tekst generowany z jej
ewidencji: miejscowość, potem *ulica* albo *ulice* i ich domy, albo domy
zaraz po nazwie miejscowości bez ulic:
`Droszew ulica Kościelna 11, 14, Gałązki Wielkie 4, od 7 do 10`. Działki
mają podany obręb: `0008.78/1`.

1. **Konfiguracja.** Do Energi nic nie jest wysyłane: nie ma ona rejestru,
   w którym można by sprawdzić adres.
2. **Aktualizacje.** Co 5 minut odczytywana jest strona wyłączeń Energi, żeby
   sprawdzić, czy lista się zmieniła; samą listę, około pół megabajta,
   integracja pobiera tylko wtedy, wspólnie dla wszystkich adresów.
3. **Dopasowanie.** Wyłączenie w powiecie i gminie adresu jest czytane
   miejsce po miejscu: miejscowość i ulica po nazwie, numer domu albo
   działka, w swoim obrębie, według tego, co wymieniono. Dopóki Energa nie
   opublikuje żadnego wyłączenia w powiecie adresu, komunikat w sekcji
   Naprawy mówi, że nie wiadomo jeszcze, czy Energa obsługuje ten adres.

## Enea Operator

Enea publikuje planowane wyłączenia i awarie każdego ze swoich 31 rejonów
dystrybucji na osobnych stronach, z godzinami zapisanymi dla maszyn
i miejscami pisanymi ręcznie, jak w TAURON-ie:
`Przeźmierowo: ul. Magazynowa od 1 do 25 nieparzyste, ul. Lotnicza 3`.
Awaria ma podany tylko przewidywany koniec.

1. **Rejon.** Rejon adresu jest ustalany raz: wyszukiwarką Enei, jako rejon,
   którego planowane wyłączenia wymieniają miejscowość, a jeśli takich nie
   ma, jej gminę; w ostateczności rejon, którego awarie ją wymieniają. Do
   tego czasu komunikat w sekcji Naprawy mówi, że nie wiadomo jeszcze, czy
   Enea obsługuje adres, a wyszukiwanie jest ponawiane, najpierw co 30 minut,
   potem coraz rzadziej, aż do co 6 godzin.
2. **Aktualizacje.** Co 5 minut pobierane są planowane wyłączenia i awarie
   rejonu, po kilka kilobajtów, wspólnie dla wszystkich adresów w nim.
3. **Dopasowanie.** W tekście każdego wyłączenia wyszukiwane są miejscowość,
   ulica i numer domu, tak jak w TAURON-ie. Awaria zaczyna się, na ile wie
   integracja, w chwili, gdy pierwszy raz ją zobaczyła, i trwa, dopóki Enea
   nie oznaczy jej jako usuniętej.

## Stoen Operator

Stoen obsługuje tylko stolicę. Jego portal awarii korzysta z publicznego
API, tak jak integracja: planowane wyłączenia z ulicami i domami na każdej
z nich (`4 - 10A, 15`) oraz awarie na liniach niskiego i wysokiego napięcia,
wymienione dom po domu i zaznaczone obszarem na mapie.

1. **Konfiguracja.** Do Stoen nic nie jest wysyłane; adres w Warszawie,
   rozpoznany po kodzie TERYT, jest podpowiadany jako adres Stoen.
2. **Aktualizacje.** Co 5 minut pobierane są wszystkie wyłączenia Stoen,
   kilka kilobajtów, wspólnie dla wszystkich adresów.
3. **Dopasowanie.** Ulica i numer domu są porównywane z tym, co wymieniono.
   Awaria, której obszar obejmuje punkt adresowy, ale lista domów go nie
   wymienia, jest *niepewna*.

## Zgłaszanie

Pasujące wyłączenia stają się stanami encji, wpisami w kalendarzu
i zdarzeniami; ich początek i koniec zmieniają stany dokładnie na czas. Gdy
tekstu operatora nie da się pewnie odczytać, wyłączenie jest zgłaszane jako
[*niepewne*](entities.md#jak-blisko-jest-wyłączenie), a nie pomijane:
fałszywy alarm jest lepszy niż przegapione wyłączenie.

Codziennie [automatyczny test](https://github.com/maciejparol/ha-poland-power-outages/actions/workflows/live-check.yml)
sprawdza, czy usługa każdego operatora wciąż odpowiada tak, jak powinna,
i zgłasza issue, gdy któraś przestanie.

## Ograniczenia

- **Nieoficjalne źródła.** Listy wyłączeń nie są udokumentowanymi API. Mogą
  się zmienić albo zacząć odrzucać zapytania; wtedy pojawi się o tym
  komunikat w sekcji Naprawy.
- **TAURON, Energa i Enea piszą miejsca tekstem.** Gdy TAURON nie wymienia
  domu, a w Enerdze i Enei zawsze, wyłączenie jest odnajdywane w tekście.
  Numery domów są zwykłym tekstem także w PGE. Nietypowe sformułowania są
  zgłaszane jako *niepewne*, a nie pomijane, co czasem oznacza fałszywy
  alarm; przegapione wyłączenie warto zgłosić w issue z dokładnym tekstem
  operatora.
- **Awarie pojawiają się z opóźnieniem.** Operator publikuje awarię, gdy
  ktoś ją zgłosi, a jej przewidywany koniec jest szacunkiem, który może się
  przesunąć. Enea nie podaje początku awarii: zaczyna się ona w chwili, gdy
  integracja pierwszy raz ją zobaczy.
- **Rejon PGE jest ustalany na podstawie wyłączeń.** Potrzeba co najmniej
  jednego wyłączenia opublikowanego w tym samym powiecie. Do tego czasu
  krajowa lista PGE jest sprawdzana najpierw co 30 minut, potem coraz
  rzadziej, aż do co 6 godzin, więc pierwsze wyłączenie w okolicy może
  zostać zgłoszone z opóźnieniem.
- **Nie ma prądu, nie ma Home Assistanta.** Wiadomość o awarii pod Twoim
  własnym adresem dotrze do Ciebie tylko wtedy, gdy Home Assistant i jego
  połączenie z internetem działają na UPS-ie.
- **Tylko polskie adresy**, bo geokoder obejmuje Polskę.
