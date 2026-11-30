import { CARD_TYPE, PowerOutagesCard } from "./card";
import { localizer } from "./localize";
import { PowerOutagesDashboardStrategy, STRATEGY_TYPE } from "./strategy";

const DOCUMENTATION = "https://github.com/maciejparol/ha-poland-power-outages";

interface Registry {
  type: string;
  [key: string]: unknown;
}

declare global {
  interface Window {
    customCards?: Registry[];
    customStrategies?: Registry[];
  }
  interface HTMLElementTagNameMap {
    "poland-power-outages-card": PowerOutagesCard;
  }
}

const define = (tag: string, element: CustomElementConstructor) => {
  if (!customElements.get(tag)) customElements.define(tag, element);
};

const register = (list: Registry[], entry: Registry) => {
  if (!list.some((item) => item.type === entry.type)) list.push(entry);
};

define(CARD_TYPE, PowerOutagesCard);
define(`ll-strategy-dashboard-${STRATEGY_TYPE}`, PowerOutagesDashboardStrategy);

// The frontend sets the user's language on <html> before loading extra modules.
const t = localizer(document.documentElement.lang || navigator.language);

window.customCards ??= [];
register(window.customCards, {
  type: CARD_TYPE,
  name: "Power Outages Poland",
  description: t("card.description"),
  preview: true,
  documentationURL: DOCUMENTATION,
});

window.customStrategies ??= [];
register(window.customStrategies, {
  type: STRATEGY_TYPE,
  strategyType: "dashboard",
  name: "Power Outages Poland",
  description: t("strategy.description"),
  documentationURL: DOCUMENTATION,
});

console.info(`Power Outages Poland card ${__VERSION__}`);
