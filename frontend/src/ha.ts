// The slice of the Home Assistant frontend API the card and strategy use.

export interface HassEntity {
  entity_id: string;
  state: string;
  attributes: Record<string, unknown>;
}

export interface EntityRegistryDisplayEntry {
  entity_id: string;
  device_id?: string;
  platform?: string;
  translation_key?: string;
  hidden?: boolean;
}

export interface DeviceRegistryEntry {
  id: string;
  name: string | null;
  name_by_user: string | null;
}

export interface Connection {
  /** The callback receives whatever the subscribed command sends. */
  subscribeMessage(
    callback: (message: never) => void,
    subscribeMessage: Record<string, unknown>,
  ): Promise<() => Promise<void>>;
}

export interface HomeAssistant {
  connection: Connection;
  language: string;
  locale: {
    language: string;
    time_format?: "language" | "system" | "12" | "24";
    time_zone?: "local" | "server";
  };
  config: { time_zone: string };
  states: Record<string, HassEntity | undefined>;
  entities: Record<string, EntityRegistryDisplayEntry | undefined>;
  devices: Record<string, DeviceRegistryEntry | undefined>;
}

export interface LovelaceCardConfig {
  type: string;
  [key: string]: unknown;
}

export interface LovelaceSectionConfig {
  type: "grid";
  cards: LovelaceCardConfig[];
}

export interface LovelaceViewConfig {
  title: string;
  path: string;
  icon?: string;
  type?: string;
  max_columns?: number;
  sections?: LovelaceSectionConfig[];
  cards?: LovelaceCardConfig[];
}

export interface LovelaceConfig {
  title?: string;
  views: LovelaceViewConfig[];
}

export const DOMAIN = "pge_dystrybucja_outages";

/** Return the watched locations as device id → name, in a stable order. */
export const locations = (hass: HomeAssistant): Map<string, string> => {
  const found = new Map<string, string>();
  for (const entity of Object.values(hass.entities)) {
    if (entity?.platform !== DOMAIN || !entity.device_id) continue;
    const device = hass.devices[entity.device_id];
    found.set(
      entity.device_id,
      device?.name_by_user ?? device?.name ?? entity.device_id,
    );
  }
  return new Map([...found].sort(([, a], [, b]) => a.localeCompare(b)));
};

/** Return the entity of a location with a given translation key. */
export const locationEntity = (
  hass: HomeAssistant,
  deviceId: string,
  translationKey: string,
): string | undefined =>
  Object.values(hass.entities).find(
    (entity) =>
      entity?.platform === DOMAIN &&
      entity.device_id === deviceId &&
      entity.translation_key === translationKey &&
      !entity.hidden,
  )?.entity_id;
