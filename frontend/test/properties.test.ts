// Property-based tests: invariants checked on many generated cases.
import { fc, test } from "@fast-check/vitest";
import { describe, expect } from "vitest";
import { DateFormatter } from "../src/format";
import {
  type Kind,
  type Outage,
  type Proximity,
  listed,
  slots,
  status,
} from "../src/model";
import { data, hass } from "./fixtures";

const PROXIMITIES: Proximity[] = [
  "address",
  "street",
  "locality",
  "uncertain",
  "same_street",
  "same_locality",
  "same_commune",
];
const AFFECTING = new Set<Proximity>(["address", "street", "locality", "uncertain"]);

const moment = fc.date({
  min: new Date("2026-01-01T00:00:00Z"),
  max: new Date("2027-12-31T00:00:00Z"),
  noInvalidDate: true,
});

const outageWindow = fc
  .record({
    start: moment,
    minutes: fc.option(fc.integer({ min: 1, max: 3 * 24 * 60 }), { nil: null }),
  })
  .map(({ start, minutes }) => ({
    start: start.toISOString(),
    end:
      minutes === null
        ? null
        : new Date(start.getTime() + minutes * 60_000).toISOString(),
  }));

const outage: fc.Arbitrary<Outage> = fc.record({
  id: fc.nat().map(String),
  kind: fc.constantFrom<Kind>("planned", "failure", "unknown"),
  proximity: fc.constantFrom(...PROXIMITIES),
  revoked: fc.boolean(),
  revocation_reason: fc.constant(null),
  description: fc.string(),
  windows: fc.array(outageWindow, { minLength: 1, maxLength: 3 }),
  addresses: fc.constant([]),
});

const outages = fc.uniqueArray(outage, { selector: (item) => item.id, maxLength: 6 });

describe("model", () => {
  test.prop([outages, moment])(
    "keeps windows that have not ended, by start",
    (list, now) => {
      const all = slots(data(list), now);
      for (const slot of all) {
        expect(slot.outage.revoked).toBe(false);
        expect(slot.end === null || slot.end > now).toBe(true);
      }
      const starts = all.map((slot) => slot.start.getTime());
      expect(starts).toEqual(starts.toSorted((a, b) => a - b));
    },
  );

  test.prop([outages, moment])(
    "is off exactly while an outage affects the location",
    (list, now) => {
      const current = status(data(list), now);
      const affecting = slots(data(list), now).filter((slot) =>
        AFFECTING.has(slot.outage.proximity),
      );
      const active = affecting.filter((slot) => slot.start <= now);
      if (current.power === "on") {
        expect(active).toEqual([]);
        expect(current.next).toEqual(affecting.find((slot) => slot.start > now));
        return;
      }
      expect(current.active).toEqual(active);
      const ends = active.map((slot) => slot.end);
      expect(current.restoration).toEqual(
        ends.includes(null)
          ? null
          : new Date(Math.max(...ends.map((end) => end?.getTime() ?? 0))),
      );
      if (active.some((slot) => slot.outage.kind === "failure")) {
        expect(current.kind).toBe("failure");
      }
    },
  );

  test.prop([outages, moment])(
    "shows every window once, in the status or below it",
    (list, now) => {
      const current = status(data(list), now);
      const inStatus = current.power === "off" ? current.active.length : 0;
      expect(listed(data(list), now).length + inStatus).toBe(
        slots(data(list), now).length,
      );
    },
  );
});

describe("DateFormatter", () => {
  const formatters = [new DateFormatter(hass("pl")), new DateFormatter(hass("en"))];

  test.prop([moment, fc.option(moment, { nil: null }), moment])(
    "formats any range from its start to its end",
    (start, end, now) => {
      for (const formatter of formatters) {
        const text = formatter.formatRange(start, end, now, "?");
        expect(text.startsWith(formatter.formatTime(start))).toBe(true);
        expect(text.endsWith(end === null ? "?" : formatter.formatTime(end))).toBe(
          true,
        );
      }
    },
  );

  test.prop([moment, moment])("describes any moment relative to now", (date, now) => {
    for (const formatter of formatters) {
      expect(formatter.formatRelative(date, now)).not.toBe("");
    }
  });
});
