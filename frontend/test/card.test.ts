import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import "../src/index";
import type { PowerOutagesCard } from "../src/card";
import type { HomeAssistant } from "../src/ha";
import type { LocationOutages } from "../src/model";
import { NOW, data, failure, hass, outage } from "./fixtures";

type Listener = (message: LocationOutages | { reload: true }) => void;

const mount = async (home: HomeAssistant, config: Record<string, unknown>) => {
  const card = document.createElement("poland-power-outages-card");
  card.setConfig({ type: "custom:poland-power-outages-card", ...config });
  card.hass = home;
  document.body.append(card);
  await card.updateComplete;
  return card;
};

const text = (card: PowerOutagesCard) =>
  (card.shadowRoot?.textContent ?? "").replace(/\s+/g, " ").trim();

describe("poland-power-outages-card", () => {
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
      type: "poland_power_outages/subscribe_outages",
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
    expect(shown).toContain("PGE Dystrybucja · Rejon Trynina-Steno");
  });

  it("links to the outages of the address's operator", async () => {
    const card = await mount(hass("en", subscribe), { device_id: "dev1" });
    listener?.({
      ...data([]),
      operator: { name: "TAURON Dystrybucja", page: "https://example.com/outages" },
    });
    await card.updateComplete;
    const link = card.shadowRoot?.querySelector("a");
    expect(link?.getAttribute("href")).toBe("https://example.com/outages");
    expect(link?.getAttribute("title")).toBe(
      "Outages on the TAURON Dystrybucja website",
    );
  });

  it("names a commune where the operator's areas are communes", async () => {
    const card = await mount(hass("pl", subscribe), { device_id: "dev1" });
    listener?.({
      ...data([]),
      operator: { name: "TAURON Dystrybucja", page: "https://example.com/outages" },
      area: { kind: "commune", name: "Walim" },
    });
    await card.updateComplete;
    expect(text(card)).toContain("TAURON Dystrybucja · Gmina Walim");
  });

  it("shows the description where an operator lists no addresses", async () => {
    const card = await mount(hass("en", subscribe), {
      device_id: "dev1",
      show_addresses: true,
    });
    listener?.(
      data([
        {
          ...outage(),
          addresses: [],
          description: "Pino Guowo: Mymki 2-2a, Dirina 10.",
        },
      ]),
    );
    await card.updateComplete;
    expect(text(card)).toContain("Pino Guowo: Mymki 2-2a, Dirina 10.");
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
    expect(text(card)).toContain("Choose a watched address");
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
    const Card = customElements.get("poland-power-outages-card") as unknown as {
      getStubConfig: (hass: HomeAssistant) => { device_id: string };
    };
    expect(Card.getStubConfig(hass()).device_id).toBe("dev2");
  });

  it("registers itself in the card and dashboard pickers", () => {
    expect(window.customCards?.map((card) => card.type)).toContain(
      "poland-power-outages-card",
    );
    expect(window.customStrategies?.[0]).toMatchObject({
      type: "poland-power-outages",
      strategyType: "dashboard",
    });
    expect(
      customElements.get("ll-strategy-dashboard-poland-power-outages"),
    ).toBeDefined();
  });
});

describe("poland-power-outages-card details", () => {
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
