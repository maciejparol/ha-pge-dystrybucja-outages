import { describe, expect, it } from "vitest";
import { DateFormatter } from "../src/format";
import { NOW, hass } from "./fixtures";

const pl = new DateFormatter(hass("pl"));
const en = new DateFormatter(hass("en"));
const at = (iso: string) => new Date(iso);

describe("DateFormatter", () => {
  it("formats in the time zone of Home Assistant", () => {
    expect(pl.formatTime(at("2026-11-30T13:00:00Z"))).toBe("14:00");
  });

  it("names today and tomorrow", () => {
    expect(pl.formatDay(at("2026-11-30T20:00:00+01:00"), NOW)).toBe("dzisiaj");
    expect(en.formatDay(at("2026-12-01T08:00:00+01:00"), NOW)).toBe("tomorrow");
    expect(en.formatDay(at("2026-12-03T08:00:00+01:00"), NOW)).toBe("Thu, Dec 3");
    expect(pl.formatDay(at("2026-12-03T08:00:00+01:00"), NOW)).toBe("czw., 3 gru");
  });

  it("formats ranges within a day and across midnight", () => {
    const start = at("2026-12-03T08:00:00+01:00");
    expect(pl.formatRange(start, at("2026-12-03T14:00:00+01:00"), NOW, "?")).toBe(
      "08:00–14:00",
    );
    expect(pl.formatRange(start, null, NOW, "?")).toBe("08:00 – ?");
    expect(en.formatRange(start, at("2026-12-04T02:00:00+01:00"), NOW, "?")).toBe(
      "08:00 – Fri, Dec 4 02:00",
    );
  });

  it("describes how far away a moment is", () => {
    expect(pl.formatRelative(at("2026-11-30T09:00:00+01:00"), NOW)).toBe("za 30 minut");
    expect(en.formatRelative(at("2026-11-30T12:30:00+01:00"), NOW)).toBe("in 4 hours");
    expect(en.formatRelative(at("2026-11-30T23:30:00+01:00"), NOW)).toBe("in 15 hours");
    expect(en.formatRelative(at("2026-12-03T08:00:00+01:00"), NOW)).toBe("in 3 days");
    expect(pl.formatRelative(at("2026-12-01T07:00:00+01:00"), NOW)).toBe("jutro");
  });

  it("follows the 12-hour clock setting", () => {
    const twelve = new DateFormatter({
      ...hass("en"),
      locale: { language: "en", time_format: "12" },
    });
    expect(twelve.formatTime(at("2026-11-30T13:00:00Z"))).toMatch(/^2:00\sPM$/i);
  });
});
