import type { HomeAssistant } from "../src/ha";
import type { LocationOutages, Outage } from "../src/model";

export const outage = (overrides: Partial<Outage> = {}): Outage => ({
  id: "1",
  kind: "planned",
  proximity: "address",
  revoked: false,
  revocation_reason: null,
  description: "Pino Guowo",
  windows: [{ start: "2026-12-03T08:00:00+01:00", end: "2026-12-03T14:00:00+01:00" }],
  addresses: [{ city: "Pino Guowo", street: null, numbers: "33, 33b" }],
  ...overrides,
});

export const failure = outage({
  id: "641927",
  kind: "failure",
  windows: [{ start: "2026-11-30T07:52:48+01:00", end: "2026-11-30T09:00:00+01:00" }],
});

export const data = (outages: Outage[]): LocationOutages => ({
  title: "Pino Guowo 33",
  operator: {
    name: "PGE Dystrybucja",
    page: "https://pgedystrybucja.pl/wylaczenia/planowane-wylaczenia",
  },
  area: { kind: "region", name: "Trynina-Steno" },
  fetched_at: "2026-11-30T08:25:00+01:00",
  last_update_success: true,
  scope: "address",
  lookahead_days: 14,
  outages,
});

/** 08:30 in Warsaw, during the failure. */
export const NOW = new Date("2026-11-30T08:30:00+01:00");

export const hass = (
  language = "pl",
  subscribeMessage: HomeAssistant["connection"]["subscribeMessage"] = () =>
    Promise.resolve(() => Promise.resolve()),
): HomeAssistant => ({
  connection: { subscribeMessage },
  language,
  locale: { language, time_format: "24", time_zone: "server" },
  config: { time_zone: "Europe/Warsaw" },
  states: {},
  devices: {
    dev1: { id: "dev1", name: "Pino Guowo 33", name_by_user: null },
    dev2: { id: "dev2", name: "Mymki, Dirina 10", name_by_user: "Klikin" },
  },
  entities: {
    "binary_sensor.pino_guowo_33_power_outage": {
      entity_id: "binary_sensor.pino_guowo_33_power_outage",
      device_id: "dev1",
      platform: "poland_power_outages",
      translation_key: "power_outage",
    },
    "sensor.pino_guowo_33_expected_power_restoration": {
      entity_id: "sensor.pino_guowo_33_expected_power_restoration",
      device_id: "dev1",
      platform: "poland_power_outages",
      translation_key: "power_restoration",
    },
    "calendar.pino_guowo_33_outages": {
      entity_id: "calendar.pino_guowo_33_outages",
      device_id: "dev1",
      platform: "poland_power_outages",
      translation_key: "outages",
    },
    "binary_sensor.klikin_power_outage": {
      entity_id: "binary_sensor.klikin_power_outage",
      device_id: "dev2",
      platform: "poland_power_outages",
      translation_key: "power_outage",
    },
    "light.kitchen": { entity_id: "light.kitchen", device_id: "dev9", platform: "hue" },
  },
});
