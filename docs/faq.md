# Najczęstsze pytania

## Konfiguracja

??? question "Który operator dostarcza mi prąd?"

    Ten, który na rachunku za prąd jest wymieniony jako operator systemu
    dystrybucyjnego (OSD). To nie zawsze firma, która sprzedaje Ci prąd: gdy
    sprzedawcę wybrałeś sam, rachunek wymienia obie. Podczas konfiguracji
    operator, który potwierdzi, że obsługuje adres, jest od razu zaznaczony;
    obszary operatorów pokazuje strona [Operatorzy](operators.md).

??? question "Czy mogę obserwować ogródek działkowy albo budowę bez adresu?"

    Tak: wpisz obręb i numer działki, np. `Nowa Wieś, dz. 24/35`, albo
    identyfikator działki z [Geoportalu](https://mapy.geoportal.gov.pl/).
    Zobacz [Działka bez adresu](configuration.md#działka-bez-adresu).

??? question "Mieszkam w bloku. Co wpisać?"

    Adres budynku: numer mieszkania, np. w `104 m. 5` albo `104/5`, jest
    pomijany, bo operatorzy wymieniają budynki, a nie mieszkania.

??? question "Jak obserwować kilka miejsc?"

    Dodaj integrację jeszcze raz dla każdego z nich: każdy adres to osobne
    urządzenie i może go obsługiwać inny operator.

## Wyłączenia

??? question "Operator wymienia wyłączenie pod moim adresem, a Home Assistant go nie pokazuje."

    Pobierz diagnostykę (**Ustawienia → Urządzenia oraz usługi → Power
    Outages Poland → ⋮ → Pobierz diagnostykę**; adres jest w niej ukryty)
    i [zgłoś issue](https://github.com/maciejparol/ha-poland-power-outages/issues/new/choose)
    z diagnostyką i dokładnym tekstem operatora o domach, których dotyczy
    wyłączenie. Listy numerów to zwykły tekst, a każde nowe sformułowanie
    znalezione w praktyce staje się przypadkiem testowym.

??? question "Co znaczy *Możliwe, że ten adres*?"

    Operator opisuje domy, których dotyczy wyłączenie, w sposób, którego
    integracja nie potrafi pewnie odczytać: słowami, np. *„odbiorcy zasilani
    ze stacji…”*, numerami bez ulicy albo działkami innymi niż ta pod domem.
    Takie wyłączenie jest zgłaszane jako *niepewne*, a nie pomijane. Wyłącza
    je opcja *Zgłaszaj niepewne wyłączenia* w [opcjach](configuration.md#opcje).

??? question "Pokazują się też wyłączenia z sąsiedniej ulicy."

    Opcja *Zgłaszaj wyłączenia dla* w [opcjach](configuration.md#opcje)
    obejmuje więcej niż *ten adres*. Etykieta każdego wyłączenia na karcie,
    a w automatyzacjach `proximity`, mówi,
    [jak blisko](entities.md#jak-blisko-jest-wyłączenie) adresu jest.

??? question "Wyłączenie było już ogłoszone, gdy dodałem adres, i nie dostałem powiadomienia."

    Wyłączenia znane w chwili dodania adresu są widoczne w jego encjach
    i kalendarzu, ale nie wysyłają zdarzeń, żeby dodanie adresu nie
    wywołało lawiny powiadomień. Przypomnienie przed planowanym wyłączeniem
    i tak przyjdzie, chyba że jego czas minął już w chwili dodania adresu.

??? question "Jak często są aktualizowane dane?"

    Co 5 minut. Stany zmieniają się co do minuty, gdy wyłączenie się zaczyna
    lub kończy, niezależnie od pobierania.

??? question "Co się dzieje w czasie awarii pod moim własnym adresem?"

    Home Assistant też traci zasilanie, chyba że działa na UPS-ie
    z działającym internetem. Wiadomości o awariach najbardziej przydają się
    dla innych adresów, gdy nie ma Cię w domu, albo z UPS-em. Operatorzy
    publikują awarię, gdy ktoś ją zgłosi, więc pojawia się z pewnym
    opóźnieniem.

??? question "Dlaczego wydarzenia w kalendarzu są w innym języku niż dashboard?"

    Tytuły wydarzeń w kalendarzu tworzy sam Home Assistant, w języku systemu
    (**Ustawienia → System → Ogólne**), a dashboard używa języka każdego
    użytkownika.

## Komunikaty w sekcji Naprawy

??? question "Komunikat mówi „Brak wyłączeń operatora … w pobliżu adresu …”."

    PGE Dystrybucja, Energa Operator i Enea Operator nie podają, jakie
    adresy obsługują, więc integracja ustala to na podstawie wyłączeń
    opublikowanych w pobliżu adresu: rejon PGE po powiecie, powiat Energi,
    a rejon Enei po miejscowości albo gminie. Dopóki żadnego nie ma,
    integracja dalej sprawdza, a komunikat zostaje; znika sam, gdy obszar
    jest już znany.

    Jeśli adres leży poza obszarem operatora, nic nigdy nie zostanie dla
    niego zgłoszone: zmień konfigurację adresu (menu **⋮** wpisu) i wybierz
    operatora z rachunku za prąd.

??? question "Komunikat mówi, że operator „nie obsługuje adresu …”."

    Usługa operatora twierdzi, że adres leży poza jego obszarem, więc nic nie
    zostanie dla niego zgłoszone. Zmień konfigurację adresu (menu **⋮**
    wpisu) i wybierz operatora wymienionego na rachunku za prąd jako operator
    systemu dystrybucyjnego (OSD).

??? question "Komunikat mówi, że operator „blokuje listę wyłączeń”."

    Serwer operatora odrzucił zapytanie, najpewniej przez ochronę przed
    botami. Encje pozostają niedostępne, dopóki serwer znów nie udostępni
    listy, a wtedy komunikat znika. Jeśli to trwa, sprawdź, czy jest
    aktualizacja integracji.

## Pomoc

??? question "Gdzie zadać pytanie?"

    W [Discussions](https://github.com/maciejparol/ha-poland-power-outages/discussions).
    Issues są na błędy i przegapione wyłączenia.

??? question "Jak zgłosić lukę w zabezpieczeniach?"

    Prywatnie, przez
    [formularz GitHuba](https://github.com/maciejparol/ha-poland-power-outages/security/advisories/new),
    jak opisuje [polityka bezpieczeństwa](https://github.com/maciejparol/ha-poland-power-outages/blob/main/SECURITY.md).
