import { describe, expect, it } from "vitest";
import { TRANSLATIONS, localizer, type Key } from "../src/localize";

describe("localize", () => {
  it("fills in placeholders", () => {
    expect(localizer("pl")("more", { count: 3 })).toBe("+3 więcej");
  });

  it("falls back to English", () => {
    expect(localizer("de")("status.on")).toBe("Power on");
    expect(localizer("en-GB")("status.on")).toBe("Power on");
  });

  it("keeps placeholders in every language", () => {
    const placeholders = (text: string) =>
      [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]);
    for (const [key, text] of Object.entries(TRANSLATIONS.en ?? {})) {
      expect(placeholders(TRANSLATIONS.pl?.[key as Key] ?? ""), key).toEqual(
        placeholders(text),
      );
    }
  });
});
