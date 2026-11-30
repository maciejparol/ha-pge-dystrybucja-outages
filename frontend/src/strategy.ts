import { CARD_TYPE } from "./card";
import {
  locationEntity,
  locations,
  type HomeAssistant,
  type LovelaceConfig,
  type LovelaceSectionConfig,
} from "./ha";
import { localizer } from "./localize";

export const STRATEGY_TYPE = "pge-dystrybucja-outages";

/** One section per watched address, then a calendar of all of them. */
export const buildDashboard = (hass: HomeAssistant): LovelaceConfig => {
  const t = localizer(hass.locale.language);
  const found = locations(hass);
  const sections: LovelaceSectionConfig[] = [...found.keys()].map((deviceId) => ({
    type: "grid",
    cards: [
      {
        type: `custom:${CARD_TYPE}`,
        device_id: deviceId,
        grid_options: { columns: "full" },
      },
    ],
  }));

  const calendars = [...found.keys()].flatMap((deviceId) => {
    const entity = locationEntity(hass, deviceId, "outages");
    return entity ? [entity] : [];
  });
  if (calendars.length > 0) {
    sections.push({
      type: "grid",
      cards: [
        {
          type: "heading",
          heading: t("dashboard.calendar"),
          icon: "mdi:calendar-alert",
        },
        { type: "calendar", entities: calendars, initial_view: "listWeek" },
      ],
    });
  }
  if (sections.length === 0) {
    sections.push({
      type: "grid",
      cards: [{ type: "markdown", content: t("dashboard.empty") }],
    });
  }

  return {
    title: t("dashboard.title"),
    views: [
      {
        title: t("dashboard.title"),
        path: "outages",
        icon: "mdi:transmission-tower",
        type: "sections",
        max_columns: 3,
        sections,
      },
    ],
  };
};

export class PgeDystrybucjaDashboardStrategy extends HTMLElement {
  /** Regenerate when addresses are added or renamed. */
  static readonly registryDependencies = ["entities", "devices"];

  static generate(_config: unknown, hass: HomeAssistant): Promise<LovelaceConfig> {
    return Promise.resolve(buildDashboard(hass));
  }
}
