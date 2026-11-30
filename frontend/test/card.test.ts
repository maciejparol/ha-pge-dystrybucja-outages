import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import "../src/index";
import type { PgeDystrybucjaCard } from "../src/card";
import type { HomeAssistant } from "../src/ha";
import type { LocationOutages } from "../src/model";
import { NOW, data, failure, hass, outage } from "./fixtures";

type Listener = (message: LocationOutages | { reload: true }) => void;

const mount = async (home: HomeAssistant, config: Record<string, unknown>) => {
  const card = document.createElement("pge-dystrybucja-outages-card");
  card.setConfig({ type: "custom:pge-dystrybucja-outages-card", ...config });
  card.hass = home;
  document.body.append(card);
  await card.updateComplete;
  return card;
};

const text = (card: PgeDystrybucjaCard) =>
  (card.shadowRoot?.textContent ?? "").replace(/\s+/g, " ").trim();

describe("pge-dystrybucja-outages-card", () => {
  let listener: Listener | undefined;
  const subscribe = vi.fn((callback: Listener) => {
    listener = callback;
    return Promise.resolve(() => Promise.resolve());
  });

  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date", "setInterval", "setTimeout"] });
    vi.setSystemTime(NOW);
    listener = undefined;
    subscribe.mockClear();
  });

  afterEach(() => {
    document.body.replaceChildren();
    vi.useRealTimers();
  });

  it("shows a failure in progress", async () => {
    const card = await mount(hass("pl", subscribe), { device_id: "dev1" });
    expect(subscribe).toHaveBeenCalledWith(expect.any(Function), {
      type: "pge_dystrybucja_outages/subscribe_outages",
      device_id: "dev1",
    });
    expect(text(card)).toContain("Wczytywanie");

    listener?.(data([failure, outage()]));
    await card.updateComplete;
    const shown = text(card);
    expect(shown).toContain("Pino Guowo 33");
    expect(shown).toContain("Awaria zasilania");
    expect(shown).toContain("Przewidywany powrót prądu 09:00 (za 30 minut)");
    expect(shown).toContain("czw., 3 gru");
    expect(shown).toContain("Rejon Trynina-Steno");
  });

  it("subscribes again after the integration reloads", async () => {
    const card = await mount(hass("en", subscribe), { device_id: "dev1" });
    listener?.({ reload: true });
    vi.advanceTimersByTime(2_000);
    await card.updateComplete;
    expect(subscribe).toHaveBeenCalledTimes(2);
  });

  it("asks for an address when none is configured", async () => {
    const card = await mount(hass("en", subscribe), {});
    expect(text(card)).toContain("Choose a PGE Dystrybucja address");
    expect(subscribe).not.toHaveBeenCalled();
  });

  it("reports an unknown address once instead of retrying", async () => {
    const failing = vi.fn(() => Promise.reject(new Error("not_found")));
    const home = hass("en", failing);
    const card = await mount(home, { device_id: "gone" });
    await Promise.resolve();
    await card.updateComplete;
    expect(text(card)).toContain("not available");
    card.hass = { ...home };
    await card.updateComplete;
    expect(failing).toHaveBeenCalledTimes(1);
  });

  it("offers the first address as its stub configuration", () => {
    const Card = customElements.get("pge-dystrybucja-outages-card") as unknown as {
      getStubConfig: (hass: HomeAssistant) => { device_id: string };
    };
    expect(Card.getStubConfig(hass()).device_id).toBe("dev2");
  });

  it("registers itself in the card and dashboard pickers", () => {
    expect(window.customCards?.map((card) => card.type)).toContain(
      "pge-dystrybucja-outages-card",
    );
    expect(window.customStrategies?.[0]).toMatchObject({
      type: "pge-dystrybucja-outages",
      strategyType: "dashboard",
    });
    expect(
      customElements.get("ll-strategy-dashboard-pge-dystrybucja-outages"),
    ).toBeDefined();
  });
});

describe("pge-dystrybucja-outages-card details", () => {
  it("opens the power outage sensor when the status is clicked", async () => {
    let listener: Listener | undefined;
    const home = hass(
      "pl",
      vi.fn((callback: Listener) => {
        listener = callback;
        return Promise.resolve(() => Promise.resolve());
      }),
    );
    const card = await mount(home, { device_id: "dev1" });
    listener?.(data([failure]));
    await card.updateComplete;

    const opened = vi.fn();
    card.addEventListener("hass-more-info", (event) => {
      opened((event as CustomEvent<{ entityId: string }>).detail.entityId);
    });
    card.shadowRoot?.querySelector<HTMLElement>(".status")?.click();
    expect(opened).toHaveBeenCalledWith("binary_sensor.pino_guowo_33_power_outage");
    document.body.replaceChildren();
  });
});
