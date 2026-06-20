"""Tests for the private order tools (mocked private endpoints).

The trading guardrail itself is covered in test_guardrails.py; here we use a
trading-ENABLED instance to verify the happy paths and request shapes.
"""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from ramzinex_mcp.server import build_server

from .conftest import structured

PRIVATE = "https://private.ramzinex.test"
ME = f"{PRIVATE}/exchange/api/v1.0/exchange/users/me"
ORDERS = f"{ME}/orders"


@pytest.fixture
def trading_server(set_instance):
    """Server whose default instance has a token AND trading enabled."""
    set_instance("default", api_token="tok", enable_trading=True, default=True)
    return build_server()


async def _call(server, name: str, args: dict) -> dict:
    return structured(await server.call_tool(name, args))


def _body(route) -> dict:
    return json.loads(route.calls.last.request.content.decode())


@respx.mock
async def test_get_orders_posts_filters(trading_server) -> None:
    route = respx.post(f"{ORDERS}2").mock(
        return_value=httpx.Response(200, json={"data": {"orders": []}})
    )
    result = await _call(
        trading_server,
        "ramzinex_get_orders",
        {"limit": 10, "offset": 5, "pairs": [2], "states": [1], "is_buy": True},
    )
    assert route.called
    body = _body(route)
    assert body["limit"] == 10
    assert body["offset"] == 5
    assert body["pairs"] == [2]
    assert body["states"] == [1]
    assert body["isBuy"] is True
    assert body["types"] == []
    assert "data" in result


@respx.mock
async def test_get_orders_sends_bearer(trading_server) -> None:
    route = respx.post(f"{ORDERS}2").mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    await _call(trading_server, "ramzinex_get_orders", {})
    assert route.calls.last.request.headers["Authorization2"] == "Bearer tok"


@respx.mock
async def test_get_order(trading_server) -> None:
    route = respx.get(f"{ORDERS}2/42").mock(
        return_value=httpx.Response(200, json={"data": {"id": 42}})
    )
    result = await _call(trading_server, "ramzinex_get_order", {"order_id": 42})
    assert route.called
    assert result["data"]["id"] == 42


@respx.mock
async def test_get_turnover(trading_server) -> None:
    route = respx.get(f"{ORDERS}/turnover").mock(
        return_value=httpx.Response(200, json={"data": {"turnover": 0}})
    )
    await _call(trading_server, "ramzinex_get_turnover", {"days": 7})
    assert route.called
    sent = str(route.calls.last.request.url)
    assert "days=7" in sent
    assert "readable=0" in sent
    assert "pa=1" in sent


@respx.mock
async def test_place_limit_order_ok(trading_server) -> None:
    route = respx.post(f"{ORDERS}/limit").mock(
        return_value=httpx.Response(200, json={"data": {"id": 7}})
    )
    result = await _call(
        trading_server,
        "ramzinex_place_limit_order",
        {"pair_id": 2, "amount": 0.5, "price": 1000, "type": "buy"},
    )
    assert route.called
    body = _body(route)
    assert body == {"pair_id": 2, "amount": 0.5, "price": 1000.0, "type": "buy"}
    assert result["data"]["id"] == 7


@respx.mock
async def test_place_market_order_ok(trading_server) -> None:
    route = respx.post(f"{ORDERS}/market").mock(
        return_value=httpx.Response(200, json={"data": {"id": 8}})
    )
    result = await _call(
        trading_server,
        "ramzinex_place_market_order",
        {"pair_id": 2, "amount": 1, "type": "sell"},
    )
    assert route.called
    body = _body(route)
    assert body == {"pair_id": 2, "amount": 1.0, "type": "sell"}
    assert result["data"]["id"] == 8


@respx.mock
async def test_cancel_order_ok(trading_server) -> None:
    route = respx.post(f"{ORDERS}/42/cancel").mock(
        return_value=httpx.Response(200, json={"data": {"cancelled": True}})
    )
    result = await _call(trading_server, "ramzinex_cancel_order", {"order_id": 42})
    assert route.called
    assert result["data"]["cancelled"] is True


@respx.mock
async def test_place_limit_order_bad_type_validation(trading_server) -> None:
    route = respx.post(f"{ORDERS}/limit").mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    result = await _call(
        trading_server,
        "ramzinex_place_limit_order",
        {"pair_id": 2, "amount": 1, "price": 1, "type": "hold"},
    )
    assert result["error_type"] == "validation_error"
    assert not route.called


@respx.mock
async def test_place_limit_order_non_positive_amount(trading_server) -> None:
    route = respx.post(f"{ORDERS}/limit").mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    result = await _call(
        trading_server,
        "ramzinex_place_limit_order",
        {"pair_id": 2, "amount": 0, "price": 1, "type": "buy"},
    )
    assert result["error_type"] == "validation_error"
    assert not route.called
