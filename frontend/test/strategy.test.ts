import { describe, expect, it } from "vitest";
import { buildDashboard } from "../src/strategy";
import { hass } from "./fixtures";

describe("dashboard strategy", () => {
  it("builds a section per address and a shared calendar", () => {
    const dashboard = buildDashboard(hass("pl"));
    const [view] = dashboard.views;
    expect(dashboard.title).toBe("Wyłączenia prądu");
    expect(view?.type).toBe("sections");
    const sections = view?.sections ?? [];
    expect(sections).toHaveLength(3);

    // Sorted by name: "Klikin" (renamed by the user) before "Pino Guowo 33".
    expect(sections[0]?.cards).toEqual([
      {
        type: "custom:pge-dystrybucja-outages-card",
        device_id: "dev2",
        grid_options: { columns: "full" },
      },
    ]);
    expect(sections[1]?.cards[0]?.device_id).toBe("dev1");
    expect(sections[2]?.cards[1]).toEqual({
      type: "calendar",
      entities: ["calendar.pino_guowo_33_outages"],
      initial_view: "listWeek",
    });
  });

  it("explains what to do without any address", () => {
    const empty = { ...hass("en"), entities: {} };
    const cards = buildDashboard(empty).views[0]?.sections?.[0]?.cards;
    expect(cards?.[0]?.type).toBe("markdown");
    expect(String(cards?.[0]?.content)).toContain("Add integration");
  });
});
