import { css } from "lit";

export const cardStyles = css`
  ha-card {
    overflow: hidden;
  }
  .ok {
    --tone: var(--success-color, #43a047);
  }
  .warning {
    --tone: var(--warning-color, #ffa600);
  }
  .error {
    --tone: var(--error-color, #db4437);
  }
  .status {
    display: flex;
    gap: 16px;
    align-items: center;
    padding: 16px;
    cursor: pointer;
    outline: none;
  }
  .status:focus-visible {
    background: var(--secondary-background-color);
  }
  .badge {
    flex: none;
    display: grid;
    place-items: center;
    width: 48px;
    height: 48px;
    border-radius: 50%;
    color: var(--tone);
    background: color-mix(in srgb, var(--tone) 18%, transparent);
  }
  .title {
    color: var(--secondary-text-color);
    font-size: var(--ha-font-size-s, 12px);
    letter-spacing: 0.4px;
  }
  .headline {
    color: var(--primary-text-color);
    font-size: var(--ha-font-size-xl, 20px);
    font-weight: var(--ha-font-weight-medium, 500);
    line-height: 1.3;
  }
  .detail {
    color: var(--secondary-text-color);
    font-size: var(--ha-font-size-m, 14px);
  }
  ul {
    margin: 0;
    padding: 0 16px;
    list-style: none;
  }
  li {
    display: flex;
    gap: 12px;
    padding: 10px 0;
    border-top: 1px solid var(--divider-color);
  }
  li ha-icon {
    flex: none;
    color: var(--secondary-text-color);
  }
  li.failure ha-icon {
    color: var(--error-color, #db4437);
  }
  li.active ha-icon {
    color: var(--warning-color, #ffa600);
  }
  .when {
    color: var(--primary-text-color);
    font-size: var(--ha-font-size-m, 14px);
  }
  .what,
  .addresses {
    color: var(--secondary-text-color);
    font-size: var(--ha-font-size-s, 12px);
  }
  .chip {
    display: inline-block;
    margin-inline-start: 6px;
    padding: 0 8px;
    border-radius: 9px;
    background: var(--secondary-background-color);
    color: var(--primary-text-color);
  }
  .addresses {
    margin-top: 2px;
  }
  .more {
    padding: 0 16px 8px 52px;
    color: var(--secondary-text-color);
    font-size: var(--ha-font-size-s, 12px);
  }
  .footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    padding: 4px 8px 4px 16px;
    border-top: 1px solid var(--divider-color);
    color: var(--secondary-text-color);
    font-size: var(--ha-font-size-s, 12px);
  }
  .footer a {
    display: grid;
    place-items: center;
    width: 36px;
    height: 36px;
    color: var(--secondary-text-color);
    --mdc-icon-size: 18px;
  }
  .footer .stale {
    color: var(--warning-color, #ffa600);
  }
  .message {
    padding: 16px;
    color: var(--secondary-text-color);
  }
`;
