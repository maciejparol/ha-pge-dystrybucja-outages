// The outages of a location as sent by the integration, and what they mean now.

export type Kind = "planned" | "failure" | "unknown";
export type Proximity =
  | "address"
  | "street"
  | "locality"
  | "uncertain"
  | "same_street"
  | "same_locality"
  | "same_commune";

export interface OutageWindow {
  start: string;
  end: string | null;
}

export interface Outage {
  id: string;
  kind: Kind;
  proximity: Proximity;
  revoked: boolean;
  revocation_reason: string | null;
  description: string;
  windows: OutageWindow[];
  addresses: { city: string; street: string | null; numbers: string | null }[];
}

export interface LocationOutages {
  title: string;
  operator: { name: string; page: string };
  area: { kind: "region" | "commune"; name: string } | null;
  fetched_at: string;
  last_update_success: boolean;
  scope: string;
  lookahead_days: number;
  outages: Outage[];
}

/** One window of one outage. */
export interface Slot {
  outage: Outage;
  start: Date;
  end: Date | null;
}

const AFFECTING = new Set<Proximity>(["address", "street", "locality", "uncertain"]);

export const affectsLocation = (outage: Outage): boolean =>
  AFFECTING.has(outage.proximity);

export const isActive = (slot: Slot, now: Date): boolean =>
  slot.start <= now && (slot.end === null || now < slot.end);

/** Every window that has not ended, of every outage that was not cancelled. */
export const slots = (data: LocationOutages, now: Date): Slot[] =>
  data.outages
    .filter((outage) => !outage.revoked)
    .flatMap((outage) =>
      outage.windows.map((window) => ({
        outage,
        start: new Date(window.start),
        end: window.end === null ? null : new Date(window.end),
      })),
    )
    .filter((slot) => slot.end === null || slot.end > now)
    .sort((a, b) => a.start.getTime() - b.start.getTime());

export type Status =
  | { power: "off"; kind: Kind; active: Slot[]; restoration: Date | null }
  | { power: "on"; next: Slot | undefined };

/** Is power off at the location, and until when; or when it goes off next. */
export const status = (data: LocationOutages, now: Date): Status => {
  const all = slots(data, now);
  const active = all.filter(
    (slot) => isActive(slot, now) && affectsLocation(slot.outage),
  );
  const [first] = active;
  if (first) {
    const ends = active.map((slot) => slot.end);
    const restoration = ends.includes(null)
      ? null
      : new Date(Math.max(...ends.map((end) => end?.getTime() ?? 0)));
    const failure = active.find((slot) => slot.outage.kind === "failure");
    return {
      power: "off",
      kind: (failure ?? first).outage.kind,
      active,
      restoration,
    };
  }
  const next = all.find((slot) => slot.start > now && affectsLocation(slot.outage));
  return { power: "on", next };
};

const slotKey = (slot: Slot) => `${slot.outage.id}@${String(slot.start.getTime())}`;

/** The windows to list below the status: everything not already shown in it. */
export const listed = (data: LocationOutages, now: Date): Slot[] => {
  const current = status(data, now);
  const shown = new Set(current.power === "off" ? current.active.map(slotKey) : []);
  return slots(data, now).filter((slot) => !shown.has(slotKey(slot)));
};
