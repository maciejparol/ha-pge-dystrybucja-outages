import { CARD_TYPE, PgeDystrybucjaCard } from "./card";
import { localizer } from "./localize";
import { PgeDystrybucjaDashboardStrategy, STRATEGY_TYPE } from "./strategy";

const DOCUMENTATION = "https://github.com/maciejparol/ha-pge-dystrybucja-outages";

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
    "pge-dystrybucja-outages-card": PgeDystrybucjaCard;
  }
}

const define = (tag: string, element: CustomElementConstructor) => {
  if (!customElements.get(tag)) customElements.define(tag, element);
};

const register = (list: Registry[], entry: Registry) => {
  if (!list.some((item) => item.type === entry.type)) list.push(entry);
};

define(CARD_TYPE, PgeDystrybucjaCard);
define(`ll-strategy-dashboard-${STRATEGY_TYPE}`, PgeDystrybucjaDashboardStrategy);

// The frontend sets the user's language on <html> before loading extra modules.
const t = localizer(document.documentElement.lang || navigator.language);

window.customCards ??= [];
register(window.customCards, {
  type: CARD_TYPE,
  name: "PGE Dystrybucja Outages",
  description: t("card.description"),
  preview: true,
  documentationURL: DOCUMENTATION,
});

window.customStrategies ??= [];
register(window.customStrategies, {
  type: STRATEGY_TYPE,
  strategyType: "dashboard",
  name: "PGE Dystrybucja Outages",
  description: t("strategy.description"),
  documentationURL: DOCUMENTATION,
});

console.info(`PGE Dystrybucja Outages card ${__VERSION__}`);
