---
name: ramzinex
description: >-
  Use the ramzinex-mcp tools to work with the Ramzinex (رمزینکس) cryptocurrency
  exchange — look up markets/prices, inspect an account's balances, orders,
  deposits and withdrawals, and (only when explicitly enabled) place or cancel
  orders. Trigger when the user asks about Ramzinex prices/markets, their
  Ramzinex balances or orders, or wants to trade on Ramzinex.
---

# Ramzinex MCP skill

`ramzinex-mcp` wraps the Ramzinex exchange API as MCP tools. Ramzinex has two
API surfaces and this skill helps you pick the right tool and stay safe with
money-moving actions.

- **Public (no auth):** market data — pairs, orderbooks (incl. buys/sells and
  market price estimates), prices, currencies, networks. Always available.
- **Private (auth):** account data — orders, funds/balances, deposits,
  withdrawals, addresses, rewards/commissions, API-key access management. Needs
  credentials on the instance: either a pre-issued `api_token` **or** an
  `api_key` + `secret` pair (exchanged for a token via the `getToken` login
  flow; `ramzinex_authenticate` triggers/verifies it). The live API requires TWO
  non-standard headers — `Authorization2: Bearer <token>` and
  `x-api-key: <api_key>` — which the server sends automatically.
- **Trading (gated):** placing/cancelling orders. Needs credentials **and**
  effective `trading_allowed` (`enable_trading=true` and `read_only=false`), or
  the tool returns `{"error": "trading_disabled", ...}` and does nothing.
- **Withdrawals (separately gated):** `ramzinex_submit_withdraw` /
  `ramzinex_confirm_withdraw` / `ramzinex_allocate_address` need effective
  `withdrawals_allowed` (`enable_withdrawals=true` and `read_only=false`), or the
  tool returns `{"error": "withdrawals_disabled", ...}` and does nothing.
- **Account control (separately gated):** `ramzinex_edit_general_access` /
  `ramzinex_edit_private_access` change what your API keys may do; they need
  effective `account_control_allowed` (`account_control=true` and
  `read_only=false`), or the tool returns
  `{"error": "account_control_disabled", ...}` and does nothing.

Every tool accepts an optional `instance` to choose which configured account to
use (e.g. `personal`, `bot`, `readonly`). Call `list_instances` to see what's
configured (names, base URLs, `auth_header_name`, `has_credentials`,
`auth_method`, `enable_trading`, `enable_withdrawals`, `account_control`,
`read_only`, and the effective `trading_allowed` / `withdrawals_allowed` /
`account_control_allowed`) — it never reveals credential values.

## When to use which tool

| Goal | Tool(s) |
| --- | --- |
| What markets/pairs exist? | `ramzinex_get_pairs`, `ramzinex_get_pair(pair_id)` |
| Current price / quick feed | `ramzinex_get_prices` |
| Depth / spread for a pair | `ramzinex_get_orderbook(pair_id)`, `ramzinex_get_orderbook_buys / sells(pair_id)`, `ramzinex_get_all_orderbooks` |
| Estimate fill price | `ramzinex_get_market_buy_price(pair_id, amount2)`, `ramzinex_get_market_sell_price(pair_id, amount)` |
| Supported coins / networks | `ramzinex_get_currencies`, `ramzinex_get_networks` |
| Authenticate (api_key+secret) | `ramzinex_authenticate` |
| Account balances | `ramzinex_get_funds`, `ramzinex_get_currency_fund(currency_id)`, `ramzinex_get_balance_summary`, `ramzinex_get_total_balance / available / in_orders(currency_id)`, `ramzinex_get_rial_equivalent`, `ramzinex_get_usdt_equivalent` |
| Open / past orders | `ramzinex_get_orders(...)`, `ramzinex_get_order(order_id)` |
| Trading volume | `ramzinex_get_turnover(days)` |
| Deposits | `ramzinex_get_deposits`, `ramzinex_get_currency_deposits`, `ramzinex_get_deposit`, `ramzinex_refresh_deposits(currency_id)`, `ramzinex_get_addresses(networks)` |
| Allocate a deposit address | `ramzinex_allocate_address(network_id, currency_id?)` (gated by `enable_withdrawals`; best-effort path) |
| Withdrawals (read) | `ramzinex_get_withdraws`, `ramzinex_get_currency_withdraws(currency_id)`, `ramzinex_get_withdraw(withdraw_id)` |
| Rewards / commissions | `ramzinex_get_rewards`, `ramzinex_get_commissions` (best-effort paths) |
| Place / cancel an order | `ramzinex_place_limit_order`, `ramzinex_place_market_order`, `ramzinex_cancel_order` (gated by `enable_trading`) |
| Submit / confirm a withdrawal | `ramzinex_submit_withdraw(...)`, `ramzinex_confirm_withdraw(...)` (gated by `enable_withdrawals`) |
| Edit API-key access | `ramzinex_edit_general_access(...)`, `ramzinex_edit_private_access(...)` (gated by `account_control`) |
| Discovery / health / docs | `list_instances`, `healthcheck`, `ramzinex_docs(topic?)` |

## Example sequences

### Market lookup

1. `ramzinex_get_pairs` → find the `pair_id` for the market you care about.
2. `ramzinex_get_pair(pair_id=...)` for its 24h stats.
3. `ramzinex_get_orderbook(pair_id=...)` to read current bids/asks and the spread.

(The `market_overview` prompt automates this.)

### Balance check

1. `ramzinex_get_balance_summary` for the headline numbers.
2. `ramzinex_get_funds` for per-currency detail.
3. Drill in with `ramzinex_get_available_balance(currency_id=...)` as needed.

(The `check_balances` prompt automates this.)

### Safe trading flow (money-moving — be careful)

1. `list_instances` — confirm the target instance has `has_credentials=true`
   **and** `trading_allowed=true` (i.e. `enable_trading=true` and
   `read_only=false`). If trading is disabled, STOP and tell the user to set
   `enable_trading=true` (and `read_only=false`) on that instance; do not retry.
2. `ramzinex_get_pair(pair_id)` + `ramzinex_get_orderbook(pair_id)` — sanity
   check the price and that the amount/price are reasonable.
3. Check the relevant balance covers the order.
4. Echo the exact order (pair, side, amount, price, limit vs market) back to the
   user and get an explicit confirmation.
5. Only then call `ramzinex_place_limit_order` (with `price`) or
   `ramzinex_place_market_order` (no `price`), then confirm with
   `ramzinex_get_order(order_id)`.

(The `place_trade_safely` prompt encodes this checklist.)

### Withdrawal flow (money-moving — be extra careful)

1. `list_instances` — confirm `withdrawals_allowed=true` (i.e.
   `enable_withdrawals=true` and `read_only=false`). If not, STOP.
2. `ramzinex_get_networks(currency_id=...)` — pick the correct `network_id`;
   `ramzinex_get_addresses` if you need a deposit address reference.
3. Echo the exact withdrawal (currency, amount, address, network, tag if any)
   and get explicit confirmation. Withdrawals are **irreversible**.
4. `ramzinex_submit_withdraw(currency_id, amount, address, network_id, tag?)` —
   note the returned `withdraw_id`.
5. `ramzinex_confirm_withdraw(withdraw_id, code, ga_code)` with the user's 2FA
   codes to finalize.

## Rules

- Never reveal or guess credentials (`api_token` / `api_key` / `secret`).
  `list_instances` only exposes booleans and the `auth_method`.
- Treat `ramzinex_place_*`, `ramzinex_cancel_order`, `ramzinex_submit_withdraw`,
  `ramzinex_confirm_withdraw`, and `ramzinex_allocate_address` as REAL,
  irreversible money-moving / wallet-write actions. Always confirm parameters
  first.
- `ramzinex_edit_general_access` and `ramzinex_edit_private_access` change what
  your API keys can do (security-sensitive); they are gated by `account_control`
  and need explicit confirmation.
- `ramzinex_allocate_address`, `ramzinex_get_rewards`, and
  `ramzinex_get_commissions` use best-effort paths (the pasted Postman didn't
  include their exact URLs) — confirm them against the Ramzinex panel/Postman if
  the API rejects them.
- IRR/Toman pricing: many pairs are quoted in Iranian Rial — keep units clear.
- If a private tool returns an auth error, the instance has no credentials
  configured.
- This is an unofficial integration with Ramzinex.
