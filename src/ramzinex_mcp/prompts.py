from __future__ import annotations

from mcp.server.fastmcp import FastMCP

_MARKET_OVERVIEW_DESC = (
    "Guide the model to pull Ramzinex pairs + an orderbook and summarize the "
    "market."
)
_CHECK_BALANCES_DESC = (
    "Walk the Ramzinex funds/balance tools to report what an account holds."
)
_PLACE_TRADE_SAFELY_DESC = (
    "A careful checklist for placing a Ramzinex order: confirm params and that "
    "trading is enabled before executing a REAL trade."
)
_PORTFOLIO_REPORT_DESC = (
    "Combine Ramzinex funds, open orders, and turnover into a portfolio report."
)


def register(mcp: FastMCP) -> None:
    """Register the Ramzinex prompts on ``mcp``."""

    @mcp.prompt(description=_MARKET_OVERVIEW_DESC)
    def market_overview(pair_id: str = "", instance: str = "") -> str:
        """Guide the model to pull pairs + an orderbook and summarize the market."""
        instance_hint = (
            f" Use instance='{instance}' on every tool call."
            if instance
            else " Omit 'instance' to use the default."
        )
        if pair_id:
            focus = (
                f"Focus on pair_id={pair_id}: call ramzinex_get_pair(pair_id="
                f"{pair_id}) for its 24h stats and ramzinex_get_orderbook("
                f"pair_id={pair_id}) for current depth."
            )
        else:
            focus = (
                "Call ramzinex_get_pairs to list markets, pick the most active "
                "pairs by 24h volume, then call ramzinex_get_orderbook(pair_id=...) "
                "for one or two of them."
            )
        return (
            "You are a crypto market analyst using the ramzinex-mcp tools "
            "(Ramzinex, an Iranian exchange). Produce a concise market overview."
            f"{instance_hint}\n\n"
            f"Steps:\n"
            f"1. {focus}\n"
            "2. Optionally call ramzinex_get_prices for a quick all-market price "
            "snapshot.\n"
            "3. Summarize: top movers, spread/liquidity from the orderbook, and "
            "anything notable. Note that prices for IRR pairs are in Iranian "
            "Rial/Toman.\n\n"
            "These are read-only, public endpoints — no trading is involved."
        )

    @mcp.prompt(description=_CHECK_BALANCES_DESC)
    def check_balances(instance: str = "") -> str:
        """Walk the funds/balance tools to report what an account holds."""
        instance_hint = (
            f" Use instance='{instance}' on every tool call."
            if instance
            else " Omit 'instance' to use the default account."
        )
        return (
            "You are helping the user review their Ramzinex account balances "
            "using ramzinex-mcp. These tools require an API token to be "
            f"configured for the instance.{instance_hint}\n\n"
            "Steps:\n"
            "1. Call ramzinex_get_balance_summary for a high-level view.\n"
            "2. Call ramzinex_get_funds for per-currency detail (total, "
            "available, in-orders).\n"
            "3. For any currency of interest, drill in with "
            "ramzinex_get_total_balance(currency_id), "
            "ramzinex_get_available_balance(currency_id), and "
            "ramzinex_get_in_orders_balance(currency_id).\n"
            "4. If figures look stale, call ramzinex_refresh_funds and re-read.\n\n"
            "Report holdings clearly and never reveal or guess the API token. "
            "If a tool returns an auth error, tell the user no token is "
            "configured for that instance. All of these are read-only."
        )

    @mcp.prompt(description=_PLACE_TRADE_SAFELY_DESC)
    def place_trade_safely(
        pair_id: str = "",
        type: str = "",
        amount: str = "",
        price: str = "",
        instance: str = "",
    ) -> str:
        """Careful checklist that confirms params and trading-enabled first."""
        params = (
            f"Proposed order — pair_id={pair_id or '?'}, side={type or '?'}, "
            f"amount={amount or '?'}, price={price or '(market)'}, "
            f"instance={instance or '(default)'}."
        )
        return (
            "You are about to help place a REAL order on Ramzinex via "
            "ramzinex-mcp. Real funds are at stake — proceed carefully and only "
            "after explicit user confirmation.\n\n"
            f"{params}\n\n"
            "Safety checklist (do these in order):\n"
            "1. Confirm the instance: call list_instances and verify the target "
            "instance has has_credentials=true AND trading_allowed=true. If "
            "trading_allowed is false (because enable_trading is off OR "
            "read_only is on), STOP — explain that placing/cancelling orders is "
            "disabled and the operator must set enable_trading=true and "
            "read_only=false (the tools will otherwise return a "
            "'trading_disabled' refusal).\n"
            "2. Verify the market: call ramzinex_get_pair(pair_id) and "
            "ramzinex_get_orderbook(pair_id) to sanity-check the current price "
            "and that your price/amount are reasonable.\n"
            "3. Check funds: call the relevant balance tool to confirm there is "
            "enough available balance for the side you intend to trade.\n"
            "4. Echo the exact order back to the user (pair, side, amount, "
            "price, limit vs market) and ask for an explicit 'yes' before "
            "proceeding.\n"
            "5. Only then call ramzinex_place_limit_order (with price) or "
            "ramzinex_place_market_order (no price), then confirm the result "
            "with ramzinex_get_order(order_id).\n\n"
            "Never place an order the user did not clearly approve, and never "
            "reveal the API token."
        )

    @mcp.prompt(description=_PORTFOLIO_REPORT_DESC)
    def portfolio_report(instance: str = "") -> str:
        """Combine funds + open orders + turnover into a portfolio report."""
        instance_hint = (
            f" Use instance='{instance}' on every tool call."
            if instance
            else " Omit 'instance' to use the default account."
        )
        return (
            "You are producing a portfolio report for the user's Ramzinex "
            "account using ramzinex-mcp (read-only tools; an API token must be "
            f"configured).{instance_hint}\n\n"
            "Steps:\n"
            "1. Call ramzinex_get_funds and ramzinex_get_balance_summary for "
            "current holdings across all currencies.\n"
            "2. Call ramzinex_get_orders(states=[...], limit=...) to list open "
            "orders; optionally ramzinex_get_order(order_id) for details.\n"
            "3. Call ramzinex_get_turnover(days=30) for recent trading activity.\n"
            "4. Optionally cross-reference current prices via "
            "ramzinex_get_pairs to estimate position values.\n\n"
            "Summarize: total holdings by currency, capital locked in open "
            "orders, recent turnover, and any notable concentration or risk. "
            "Do not place or cancel anything, and never reveal the API token."
        )
