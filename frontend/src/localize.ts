const en = {
  "card.description":
    "Power outages and failures announced by PGE Dystrybucja for a watched address.",
  "strategy.description":
    "A ready-made dashboard with every address watched by PGE Dystrybucja.",
  loading: "Loading…",
  "error.no_device": "Choose a PGE Dystrybucja address in the card settings.",
  "error.not_found": "This PGE Dystrybucja address is not available.",
  "status.on": "Power on",
  "status.failure": "Power failure",
  "status.planned": "Planned outage in progress",
  "status.unknown": "Power outage",
  "status.restoration": "Power expected back {when}",
  "status.no_estimate": "No estimate when power returns",
  "status.next": "Next planned outage {when}",
  "status.none": "No outages announced",
  "kind.planned": "Planned outage",
  "kind.failure": "Failure",
  "kind.unknown": "Outage",
  "proximity.address": "This address",
  "proximity.street": "Whole street",
  "proximity.locality": "Whole locality",
  "proximity.uncertain": "Possibly this address",
  "proximity.same_street": "Same street",
  "proximity.same_locality": "Same locality",
  "proximity.same_commune": "Same commune",
  ongoing: "ongoing",
  "end.unknown": "end unknown",
  more: "+{count} more",
  updated: "As of {time}",
  region: "Region {name}",
  stale: "Not refreshed; as of {time}",
  "link.pge": "Outages on the PGE Dystrybucja website",
  "status.details": "Show details",
  "editor.device_id": "Address",
  "editor.title": "Title",
  "editor.max_items": "Maximum number of outages listed",
  "editor.show_addresses": "Show the affected addresses",
  "dashboard.title": "Power outages",
  "dashboard.calendar": "Calendar",
  "dashboard.empty":
    "No address is watched yet. Add one in Settings → Devices & services → Add integration → PGE Dystrybucja Outages.",
} as const;

export type Key = keyof typeof en;

const pl: Record<Key, string> = {
  "card.description":
    "Wyłączenia prądu i awarie ogłaszane przez PGE Dystrybucja dla obserwowanego adresu.",
  "strategy.description":
    "Gotowy dashboard ze wszystkimi adresami obserwowanymi w PGE Dystrybucja.",
  loading: "Wczytywanie…",
  "error.no_device": "Wybierz adres PGE Dystrybucja w ustawieniach karty.",
  "error.not_found": "Ten adres PGE Dystrybucja jest niedostępny.",
  "status.on": "Prąd jest",
  "status.failure": "Awaria zasilania",
  "status.planned": "Trwa planowane wyłączenie",
  "status.unknown": "Brak prądu",
  "status.restoration": "Przewidywany powrót prądu {when}",
  "status.no_estimate": "Brak prognozy powrotu prądu",
  "status.next": "Następne planowane wyłączenie {when}",
  "status.none": "Brak zapowiedzianych wyłączeń",
  "kind.planned": "Planowane wyłączenie",
  "kind.failure": "Awaria",
  "kind.unknown": "Wyłączenie",
  "proximity.address": "Ten adres",
  "proximity.street": "Cała ulica",
  "proximity.locality": "Cała miejscowość",
  "proximity.uncertain": "Możliwe, że ten adres",
  "proximity.same_street": "Ta sama ulica",
  "proximity.same_locality": "Ta sama miejscowość",
  "proximity.same_commune": "Ta sama gmina",
  ongoing: "trwa",
  "end.unknown": "koniec nieznany",
  more: "+{count} więcej",
  updated: "Stan na {time}",
  region: "Rejon {name}",
  stale: "Nieodświeżone; stan na {time}",
  "link.pge": "Wyłączenia na stronie PGE Dystrybucja",
  "status.details": "Pokaż szczegóły",
  "editor.device_id": "Adres",
  "editor.title": "Tytuł",
  "editor.max_items": "Maksymalna liczba wyłączeń na liście",
  "editor.show_addresses": "Pokazuj objęte adresy",
  "dashboard.title": "Wyłączenia prądu",
  "dashboard.calendar": "Kalendarz",
  "dashboard.empty":
    "Żaden adres nie jest jeszcze obserwowany. Dodaj go w Ustawienia → Urządzenia oraz usługi → Dodaj integrację → PGE Dystrybucja Outages.",
};

export const TRANSLATIONS: Record<string, Record<Key, string>> = { en, pl };

export type Localize = (key: Key, values?: Record<string, string | number>) => string;

export const localizer = (language: string | undefined): Localize => {
  const strings = TRANSLATIONS[(language ?? "en").split("-")[0] ?? "en"] ?? en;
  return (key, values) =>
    strings[key].replace(/\{(\w+)\}/g, (placeholder, name: string) =>
      values && name in values ? String(values[name]) : placeholder,
    );
};
