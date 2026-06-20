"""Tests for the MCP prompts exposed by ramzinex-mcp."""

from __future__ import annotations

import pytest

from ramzinex_mcp.server import build_server

EXPECTED_PROMPTS = {
    "market_overview",
    "check_balances",
    "place_trade_safely",
    "portfolio_report",
}


async def test_list_prompts_present_with_descriptions() -> None:
    prompts = await build_server().list_prompts()
    names = {p.name for p in prompts}
    assert EXPECTED_PROMPTS <= names
    for prompt in prompts:
        assert prompt.description and prompt.description.strip(), (
            f"prompt {prompt.name} has an empty description"
        )


@pytest.mark.parametrize("name", sorted(EXPECTED_PROMPTS))
async def test_render_prompt_returns_messages(name) -> None:
    server = build_server()
    result = await server.get_prompt(name, {})
    assert result.messages, f"prompt {name} rendered no messages"
    for msg in result.messages:
        text = getattr(msg.content, "text", None)
        assert text and text.strip(), f"prompt {name} produced empty message text"


async def test_market_overview_mentions_tools() -> None:
    server = build_server()
    result = await server.get_prompt("market_overview", {"pair_id": "2"})
    text = " ".join(m.content.text for m in result.messages)
    assert "ramzinex_get_pair" in text
    assert "ramzinex_get_orderbook" in text


async def test_place_trade_safely_warns_about_enable_trading() -> None:
    server = build_server()
    result = await server.get_prompt(
        "place_trade_safely",
        {"pair_id": "2", "type": "buy", "amount": "1", "price": "1000"},
    )
    text = " ".join(m.content.text for m in result.messages)
    assert "enable_trading" in text
    assert "list_instances" in text
    assert "pair_id=2" in text


async def test_check_balances_walks_funds_tools() -> None:
    server = build_server()
    result = await server.get_prompt("check_balances", {})
    text = " ".join(m.content.text for m in result.messages)
    assert "ramzinex_get_funds" in text
    assert "ramzinex_get_balance_summary" in text


async def test_portfolio_report_combines_sources() -> None:
    server = build_server()
    result = await server.get_prompt("portfolio_report", {})
    text = " ".join(m.content.text for m in result.messages)
    assert "ramzinex_get_funds" in text
    assert "ramzinex_get_orders" in text
    assert "ramzinex_get_turnover" in text
