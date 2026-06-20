"""Tests for server assembly and tool/prompt registration."""

from __future__ import annotations

from ramzinex_mcp import __version__, build_server, catalog

NO_INSTANCE = {"ramzinex_docs", "list_instances"}
CATALOG_NAMES = {t["name"] for t in catalog.TOOLS}

EXPECTED_TOOLS = {
    "ramzinex_get_pairs",
    "ramzinex_get_pair",
    "ramzinex_get_orderbook",
    "ramzinex_get_all_orderbooks",
    "ramzinex_get_orderbook_buys",
    "ramzinex_get_orderbook_sells",
    "ramzinex_get_market_buy_price",
    "ramzinex_get_market_sell_price",
    "ramzinex_get_prices",
    "ramzinex_get_currencies",
    "ramzinex_get_networks",
    "ramzinex_authenticate",
    "ramzinex_edit_general_access",
    "ramzinex_edit_private_access",
    "ramzinex_get_orders",
    "ramzinex_get_order",
    "ramzinex_place_limit_order",
    "ramzinex_place_market_order",
    "ramzinex_cancel_order",
    "ramzinex_get_turnover",
    "ramzinex_get_funds",
    "ramzinex_get_currency_fund",
    "ramzinex_get_balance_summary",
    "ramzinex_get_total_balance",
    "ramzinex_get_available_balance",
    "ramzinex_get_in_orders_balance",
    "ramzinex_get_rial_equivalent",
    "ramzinex_get_usdt_equivalent",
    "ramzinex_refresh_funds",
    "ramzinex_get_addresses",
    "ramzinex_allocate_address",
    "ramzinex_get_deposits",
    "ramzinex_get_currency_deposits",
    "ramzinex_get_deposit",
    "ramzinex_refresh_deposits",
    "ramzinex_get_withdraws",
    "ramzinex_get_currency_withdraws",
    "ramzinex_get_withdraw",
    "ramzinex_submit_withdraw",
    "ramzinex_confirm_withdraw",
    "ramzinex_get_rewards",
    "ramzinex_get_commissions",
    "healthcheck",
    "list_instances",
    "ramzinex_docs",
}


def test_version() -> None:
    assert __version__ == "0.3.0"


def test_server_name() -> None:
    assert build_server().name == "ramzinex-mcp"


async def test_all_catalog_tools_registered() -> None:
    tools = await build_server().list_tools()
    names = {t.name for t in tools}
    assert names == CATALOG_NAMES
    assert names == EXPECTED_TOOLS
    assert len(tools) == len(EXPECTED_TOOLS)


async def test_every_tool_has_description_and_instance() -> None:
    tools = await build_server().list_tools()
    for tool in tools:
        assert tool.description and tool.description.strip(), (
            f"{tool.name} missing description"
        )
        props = (tool.inputSchema or {}).get("properties", {})
        if tool.name in NO_INSTANCE:
            assert "instance" not in props, f"{tool.name} should not take instance"
        else:
            assert "instance" in props, f"{tool.name} missing instance param"


async def test_trading_tools_warn_in_description() -> None:
    tools = {t.name: t for t in await build_server().list_tools()}
    for name in (
        "ramzinex_place_limit_order",
        "ramzinex_place_market_order",
        "ramzinex_cancel_order",
    ):
        desc = tools[name].description
        assert "REAL" in desc or "real" in desc or "WARNING" in desc, (
            f"{name} description should warn about real trades"
        )


async def test_prompts_registered() -> None:
    prompts = await build_server().list_prompts()
    names = {p.name for p in prompts}
    assert {
        "market_overview",
        "check_balances",
        "place_trade_safely",
        "portfolio_report",
    } <= names
