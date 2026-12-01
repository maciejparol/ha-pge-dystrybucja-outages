import {
  LitElement,
  html,
  nothing,
  type PropertyValues,
  type TemplateResult,
} from "lit";
import { DateFormatter } from "./format";
import {
  DOMAIN,
  locationEntity,
  locations,
  type HomeAssistant,
  type LovelaceCardConfig,
} from "./ha";
import { localizer, type Key, type Localize } from "./localize";
import {
  isActive,
  listed,
  status,
  type LocationOutages,
  type Slot,
  type Status,
} from "./model";
import { cardStyles } from "./styles";

export const CARD_TYPE = "poland-power-outages-card";
const CLOCK_MS = 30_000;
const RESUBSCRIBE_MS = 2_000;
const DEFAULT_MAX_ITEMS = 5;

export interface PowerOutagesCardConfig extends LovelaceCardConfig {
  device_id?: string;
  title?: string;
  max_items?: number;
  show_addresses?: boolean;
}

type Message = LocationOutages | { reload: true };
type CardError = "no_device" | "not_found";

const KIND_ICONS = {
  planned: "mdi:calendar-clock",
  failure: "mdi:flash-alert",
  unknown: "mdi:transmission-tower-off",
} as const;

export class PowerOutagesCard extends LitElement {
  static override styles = cardStyles;

  static override properties = {
    hass: { attribute: false },
    config: { state: true },
    data: { state: true },
    error: { state: true },
    now: { state: true },
  };

  declare hass: HomeAssistant | undefined;
  declare config: PowerOutagesCardConfig | undefined;
  declare data: LocationOutages | undefined;
  declare error: CardError | undefined;
  declare now: Date;

  private unsubscribe: Promise<() => Promise<void>> | undefined;
  private subscribedTo: string | undefined;
  private failedFor: string | undefined;
  private clock: number | undefined;
  private retry: number | undefined;

  constructor() {
    super();
    this.now = new Date();
  }

  static getConfigForm() {
    const t = localizer(document.documentElement.lang);
    return {
      schema: [
        {
          name: "device_id",
          required: true,
          selector: { device: { filter: { integration: DOMAIN } } },
        },
        { name: "title", selector: { text: {} } },
        {
          name: "max_items",
          selector: { number: { min: 1, max: 20, mode: "box" } },
        },
        { name: "show_addresses", selector: { boolean: {} } },
      ],
      computeLabel: (schema: { name: string }) => t(`editor.${schema.name}` as Key),
    };
  }

  static getStubConfig(hass: HomeAssistant): Omit<PowerOutagesCardConfig, "type"> {
    const [first] = locations(hass).keys();
    return { device_id: first ?? "" };
  }

  setConfig(config: PowerOutagesCardConfig): void {
    this.config = config;
  }

  getCardSize(): number {
    return 2 + Math.min(this.config?.max_items ?? DEFAULT_MAX_ITEMS, 5);
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  override connectedCallback(): void {
    super.connectedCallback();
    this.clock = window.setInterval(() => {
      this.now = new Date();
    }, CLOCK_MS);
    this.subscribe();
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    window.clearInterval(this.clock);
    window.clearTimeout(this.retry);
    this.stopSubscription();
  }

  protected override willUpdate(changed: PropertyValues<this>): void {
    if (changed.has("hass") || changed.has("config")) this.subscribe();
  }

  private subscribe(): void {
    if (!this.hass || !this.config || !this.isConnected) return;
    const deviceId = this.config.device_id;
    if (!deviceId) {
      this.stopSubscription();
      this.error = "no_device";
      return;
    }
    if (this.subscribedTo === deviceId || this.failedFor === deviceId) return;

    this.stopSubscription();
    this.subscribedTo = deviceId;
    this.failedFor = undefined;
    this.error = undefined;
    this.data = undefined;
    const subscription = this.hass.connection.subscribeMessage(
      (message: Message) => {
        this.receive(message);
      },
      { type: `${DOMAIN}/subscribe_outages`, device_id: deviceId },
    );
    this.unsubscribe = subscription;
    subscription.catch(() => {
      if (this.unsubscribe !== subscription) return;
      this.unsubscribe = undefined;
      this.subscribedTo = undefined;
      this.failedFor = deviceId;
      this.error = "not_found";
    });
  }

  private receive(message: Message): void {
    if ("reload" in message) {
      // The integration reloaded; its new instance takes a moment to start.
      this.stopSubscription();
      this.retry = window.setTimeout(() => {
        this.subscribe();
      }, RESUBSCRIBE_MS);
      return;
    }
    this.data = message;
    this.now = new Date();
  }

  private stopSubscription(): void {
    const unsubscribe = this.unsubscribe;
    this.unsubscribe = undefined;
    this.subscribedTo = undefined;
    unsubscribe?.then((stop) => stop()).catch(() => undefined);
  }

  protected override render(): TemplateResult | typeof nothing {
    if (!this.config || !this.hass) return nothing;
    const t = localizer(this.hass.locale.language);
    if (this.error) return this.renderMessage(t(`error.${this.error}`));
    if (!this.data) return this.renderMessage(t("loading"));

    const data = this.data;
    const format = new DateFormatter(this.hass);
    const rows = listed(data, this.now);
    const max = this.config.max_items ?? DEFAULT_MAX_ITEMS;
    return html`
      <ha-card>
        ${this.renderStatus(status(data, this.now), data, format, t)}
        ${
          rows.length > 0
            ? html`<ul>
                ${rows.slice(0, max).map((slot) => this.renderSlot(slot, format, t))}
              </ul>`
            : nothing
        }
        ${
          rows.length > max
            ? html`<div class="more">${t("more", { count: rows.length - max })}</div>`
            : nothing
        }
        ${this.renderFooter(data, format, t)}
      </ha-card>
    `;
  }

  private renderMessage(text: string): TemplateResult {
    return html`<ha-card><div class="message">${text}</div></ha-card>`;
  }

  private renderStatus(
    current: Status,
    data: LocationOutages,
    format: DateFormatter,
    t: Localize,
  ): TemplateResult {
    const title = this.config?.title ?? data.title;
    let tone: string, icon: string, headline: string, detail: string;
    if (current.power === "off") {
      tone = current.kind === "failure" ? "error" : "warning";
      icon =
        current.kind === "failure" ? "mdi:flash-alert" : "mdi:transmission-tower-off";
      headline = t(`status.${current.kind}`);
      detail = current.restoration
        ? t("status.restoration", { when: this.when(current.restoration, format) })
        : t("status.no_estimate");
    } else {
      tone = "ok";
      icon = "mdi:transmission-tower";
      headline = t("status.on");
      const next = current.next;
      detail = next
        ? t("status.next", {
            when: `${format.formatDay(next.start, this.now)}, ${format.formatRange(
              next.start,
              next.end,
              this.now,
              t("end.unknown"),
            )}`,
          })
        : t("status.none");
    }
    return html`
      <div
        class="status ${tone}"
        role="button"
        tabindex="0"
        aria-label=${t("status.details")}
        @click=${this.showDetails}
        @keydown=${this.showDetailsOnKey}
      >
        <div class="badge"><ha-icon .icon=${icon}></ha-icon></div>
        <div>
          <div class="title">${title}</div>
          <div class="headline">${headline}</div>
          <div class="detail">${detail}</div>
        </div>
      </div>
    `;
  }

  /** Open the more-info dialog of the location's power outage sensor. */
  private showDetails = (): void => {
    const deviceId = this.config?.device_id;
    const entityId =
      this.hass && deviceId
        ? locationEntity(this.hass, deviceId, "power_outage")
        : undefined;
    if (!entityId) return;
    this.dispatchEvent(
      new CustomEvent("hass-more-info", {
        detail: { entityId },
        bubbles: true,
        composed: true,
      }),
    );
  };

  private showDetailsOnKey = (event: KeyboardEvent): void => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      this.showDetails();
    }
  };

  /** "14:00 (in 2 hours)", with the day when it is not today. */
  private when(date: Date, format: DateFormatter): string {
    const time =
      format.daysBetween(this.now, date) === 0
        ? format.formatTime(date)
        : `${format.formatDay(date, this.now)} ${format.formatTime(date)}`;
    return `${time} (${format.formatRelative(date, this.now)})`;
  }

  private renderSlot(slot: Slot, format: DateFormatter, t: Localize): TemplateResult {
    const { outage } = slot;
    const active = isActive(slot, this.now);
    const day = format.formatDay(slot.start, this.now);
    const relative = format.formatRelative(slot.start, this.now);
    return html`
      <li class="${outage.kind} ${active ? "active" : ""}">
        <ha-icon .icon=${KIND_ICONS[outage.kind]}></ha-icon>
        <div>
          <div class="when">
            ${day},
            ${format.formatRange(slot.start, slot.end, this.now, t("end.unknown"))}
          </div>
          <div class="what">
            ${t(`kind.${outage.kind}`)}${
              active
                ? ` · ${t("ongoing")}`
                : relative === day
                  ? nothing
                  : ` · ${relative}`
            }
            ${
              outage.proximity === "address"
                ? nothing
                : html`<span class="chip">${t(`proximity.${outage.proximity}`)}</span>`
            }
          </div>
          ${
            this.config?.show_addresses
              ? html`<div class="addresses">
                  ${
                    outage.addresses.length
                      ? outage.addresses
                          .map((address) =>
                            [
                              [address.city, address.street].filter(Boolean).join(", "),
                              address.numbers,
                            ]
                              .filter(Boolean)
                              .join(": "),
                          )
                          .join(" · ")
                      : outage.description
                  }
                </div>`
              : nothing
          }
        </div>
      </li>
    `;
  }

  private renderFooter(
    data: LocationOutages,
    format: DateFormatter,
    t: Localize,
  ): TemplateResult {
    const fetched = new Date(data.fetched_at);
    const time =
      format.daysBetween(fetched, this.now) === 0
        ? format.formatTime(fetched)
        : `${format.formatDay(fetched, this.now)} ${format.formatTime(fetched)}`;
    return html`
      <div class="footer">
        <span>
          <span class="operator">${data.operator.name}</span> ·
          ${
            data.area
              ? html`<span class="area"
                    >${t(`area.${data.area.kind}`, { name: data.area.name })}</span
                  >
                  · `
              : nothing
          }
          ${
            data.last_update_success
              ? t("updated", { time })
              : html`<span class="stale">${t("stale", { time })}</span>`
          }
        </span>
        <a
          href=${data.operator.page}
          target="_blank"
          rel="noreferrer"
          title=${t("link.operator", { operator: data.operator.name })}
          aria-label=${t("link.operator", { operator: data.operator.name })}
          ><ha-icon icon="mdi:open-in-new"></ha-icon
        ></a>
      </div>
    `;
  }
}
