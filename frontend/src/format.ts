import type { HomeAssistant } from "./ha";

const MINUTE = 60_000;
const HOUR = 60 * MINUTE;

/** Format dates the way Home Assistant is set up to show them. */
export class DateFormatter {
  readonly language: string;
  private readonly timeZone: string | undefined;
  private readonly time: Intl.DateTimeFormat;
  private readonly day: Intl.DateTimeFormat;
  private readonly isoDay: Intl.DateTimeFormat;
  private readonly relative: Intl.RelativeTimeFormat;

  constructor(hass: Pick<HomeAssistant, "locale" | "config" | "language">) {
    this.language = hass.locale.language || hass.language;
    this.timeZone =
      hass.locale.time_zone === "local" ? undefined : hass.config.time_zone;
    const hourCycle = { "12": "h12", "24": "h23" } as const;
    const cycle =
      hass.locale.time_format === "12" || hass.locale.time_format === "24"
        ? hourCycle[hass.locale.time_format]
        : undefined;
    // Like Home Assistant: "08:00" on a 24-hour clock, "8:00 AM" on a 12-hour one.
    const twelveHour =
      (cycle ??
        new Intl.DateTimeFormat(this.language, { hour: "numeric" }).resolvedOptions()
          .hourCycle) === "h12" ||
      new Intl.DateTimeFormat(this.language, {
        hour: "numeric",
        hourCycle: cycle,
      }).resolvedOptions().hourCycle === "h11";
    this.time = new Intl.DateTimeFormat(this.language, {
      hour: twelveHour ? "numeric" : "2-digit",
      minute: "2-digit",
      timeZone: this.timeZone,
      ...(cycle ? { hourCycle: cycle } : {}),
    });
    this.day = new Intl.DateTimeFormat(this.language, {
      weekday: "short",
      day: "numeric",
      month: "short",
      timeZone: this.timeZone,
    });
    this.isoDay = new Intl.DateTimeFormat("en-CA", { timeZone: this.timeZone });
    this.relative = new Intl.RelativeTimeFormat(this.language, { numeric: "auto" });
  }

  formatTime(date: Date): string {
    return this.time.format(date);
  }

  /** Calendar days from ``now`` to ``date`` in the configured time zone. */
  daysBetween(now: Date, date: Date): number {
    const midnight = (value: Date) => Date.parse(this.isoDay.format(value));
    return Math.round((midnight(date) - midnight(now)) / (24 * HOUR));
  }

  /** "today", "tomorrow", or a short date such as "Thu, 4 Dec". */
  formatDay(date: Date, now: Date): string {
    const days = this.daysBetween(now, date);
    return days === 0 || days === 1
      ? this.relative.format(days, "day")
      : this.day.format(date);
  }

  /** "08:00–14:00", or with the end day when the window spans midnight. */
  formatRange(start: Date, end: Date | null, now: Date, unknownEnd: string): string {
    const from = this.formatTime(start);
    if (end === null) return `${from} – ${unknownEnd}`;
    const to = this.formatTime(end);
    return this.daysBetween(start, end) === 0
      ? `${from}–${to}`
      : `${from} – ${this.formatDay(end, now)} ${to}`;
  }

  /** "in 25 minutes", "in 3 hours" (the same day), "tomorrow", "in 3 days". */
  formatRelative(date: Date, now: Date): string {
    const delta = date.getTime() - now.getTime();
    if (Math.abs(delta) < HOUR) {
      return this.relative.format(Math.round(delta / MINUTE), "minute");
    }
    const days = this.daysBetween(now, date);
    return days === 0
      ? this.relative.format(Math.round(delta / HOUR), "hour")
      : this.relative.format(days, "day");
  }
}
