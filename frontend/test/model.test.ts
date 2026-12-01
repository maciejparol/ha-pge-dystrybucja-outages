import { describe, expect, it } from "vitest";
import { listed, slots, status } from "../src/model";
import { NOW, data, failure, outage } from "./fixtures";

describe("status", () => {
  it("reports a failure in progress and when power returns", () => {
    const current = status(data([failure, outage()]), NOW);
    expect(current.power).toBe("off");
    if (current.power !== "off") return;
    expect(current.kind).toBe("failure");
    expect(current.restoration?.toISOString()).toBe("2026-11-30T08:00:00.000Z");
  });

  it("has no estimate when any active outage has no end", () => {
    const openEnded = outage({
      kind: "failure",
      windows: [{ start: "2026-11-30T08:00:00+01:00", end: null }],
    });
    const current = status(data([failure, openEnded]), NOW);
    expect(current.power === "off" && current.restoration).toBeNull();
  });

  it("names the next planned outage when power is on", () => {
    const later = new Date("2026-11-30T09:30:00+01:00");
    const current = status(data([failure, outage()]), later);
    expect(current.power).toBe("on");
    expect(current.power === "on" && current.next?.outage.id).toBe("1");
  });

  it("ignores outages that do not affect the location", () => {
    const nearby = { ...failure, proximity: "same_street" as const };
    expect(status(data([nearby]), NOW).power).toBe("on");
  });

  it("ignores cancelled outages", () => {
    const cancelled = { ...failure, revoked: true };
    expect(status(data([cancelled]), NOW).power).toBe("on");
  });
});

describe("slots", () => {
  it("lists each remaining window in order", () => {
    const twoDays = outage({
      id: "2",
      windows: [
        { start: "2026-12-05T08:00:00+01:00", end: "2026-12-05T12:00:00+01:00" },
        { start: "2026-12-04T08:00:00+01:00", end: "2026-12-04T12:00:00+01:00" },
        { start: "2026-11-29T08:00:00+01:00", end: "2026-11-29T12:00:00+01:00" },
      ],
    });
    expect(slots(data([twoDays]), NOW).map((slot) => slot.start.getDate())).toEqual([
      4, 5,
    ]);
  });

  it("leaves out what the status already shows", () => {
    expect(listed(data([failure, outage()]), NOW).map((s) => s.outage.id)).toEqual([
      "1",
    ]);
  });
});
