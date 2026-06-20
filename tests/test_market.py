"""Tests for the public market-data tools (mocked public endpoints)."""

from __future__ import annotations

import httpx
import pytest
import respx

from ramzinex_mcp.server import build_server

from .conftest import structured

PUBLIC = "https://publicapi.ramzinex.test"
PRIVATE = "https://private.ramzinex.test"
V1 = f"{PUBLIC}/exchange/api/v1.0/exchange"


@pytest.fixture
def server(set_instance):
    """Server with a single ``default`` instance (no token needed for public)."""
    set_instance("default", default=True)
    return build_server()


async def _call(server, name: str, args: dict) -> dict:
    return structured(await server.call_tool(name, args))


@respx.mock
async def test_get_pairs(server) -> None:
    route = respx.get(f"{V1}/pairs").mock(
        return_value=httpx.Response(
            200,
            json={
                "status": 0,
                "data": [
                    {"pair_id": 2, "base_currency_symbol": {"en": "btc"}},
                    {"pair_id": 1, "base_currency_symbol": {"en": "usdt"}},
                ],
            },
        )
    )
    result = await _call(server, "ramzinex_get_pairs", {})
    assert route.called
    assert result["status"] == 0
    assert len(result["data"]) == 2


@respx.mock
async def test_get_pair(server) -> None:
    route = respx.get(f"{V1}/pairs/2").mock(
        return_value=httpx.Response(200, json={"data": {"pair_id": 2}})
    )
    result = await _call(server, "ramzinex_get_pair", {"pair_id": 2})
    assert route.called
    assert result["data"]["pair_id"] == 2


async def test_get_pair_bad_id(server) -> None:
    result = await _call(server, "ramzinex_get_pair", {"pair_id": -5})
    assert result["error_type"] == "validation_error"


@respx.mock
async def test_get_orderbook(server) -> None:
    route = respx.get(f"{V1}/orderbooks/2/buys_sells").mock(
        return_value=httpx.Response(
            200,
            json={"data": {"buys": [[100, 1]], "sells": [[101, 2]]}},
        )
    )
    result = await _call(server, "ramzinex_get_orderbook", {"pair_id": 2})
    assert route.called
    assert "buys" in result["data"]


@respx.mock
async def test_get_all_orderbooks(server) -> None:
    route = respx.get(f"{V1}/orderbooks/buys_sells").mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    result = await _call(server, "ramzinex_get_all_orderbooks", {})
    assert route.called
    assert "data" in result


@respx.mock
async def test_get_orderbook_buys(server) -> None:
    route = respx.get(f"{V1}/orderbooks/2/buys").mock(
        return_value=httpx.Response(200, json={"data": [[100, 1]]})
    )
    result = await _call(server, "ramzinex_get_orderbook_buys", {"pair_id": 2})
    assert route.called
    assert result["data"] == [[100, 1]]


@respx.mock
async def test_get_orderbook_sells(server) -> None:
    route = respx.get(f"{V1}/orderbooks/2/sells").mock(
        return_value=httpx.Response(200, json={"data": [[101, 2]]})
    )
    result = await _call(server, "ramzinex_get_orderbook_sells", {"pair_id": 2})
    assert route.called
    assert result["data"] == [[101, 2]]


@respx.mock
async def test_get_market_buy_price(server) -> None:
    route = respx.get(f"{V1}/orderbooks/2/market_buy_price").mock(
        return_value=httpx.Response(200, json={"data": {"price": 123}})
    )
    result = await _call(
        server, "ramzinex_get_market_buy_price", {"pair_id": 2, "amount2": 1000000}
    )
    assert route.called
    assert "amount2=1000000" in str(route.calls.last.request.url)
    assert result["data"]["price"] == 123


@respx.mock
async def test_get_market_sell_price(server) -> None:
    route = respx.get(f"{V1}/orderbooks/2/market_sell_price").mock(
        return_value=httpx.Response(200, json={"data": {"price": 99}})
    )
    result = await _call(
        server, "ramzinex_get_market_sell_price", {"pair_id": 2, "amount": 0.5}
    )
    assert route.called
    assert "amount=0.5" in str(route.calls.last.request.url)
    assert result["data"]["price"] == 99


async def test_market_buy_price_bad_amount(server) -> None:
    result = await _call(
        server, "ramzinex_get_market_buy_price", {"pair_id": 2, "amount2": 0}
    )
    assert result["error_type"] == "validation_error"


@respx.mock
async def test_get_prices(server) -> None:
    route = respx.get(f"{PUBLIC}/exchange/api/exchange/prices").mock(
        return_value=httpx.Response(200, json={"data": [{"p": 1}]})
    )
    result = await _call(server, "ramzinex_get_prices", {})
    assert route.called
    assert result["data"] == [{"p": 1}]


@respx.mock
async def test_get_currencies(server) -> None:
    route = respx.get(f"{V1}/currencies").mock(
        return_value=httpx.Response(
            200, json={"data": [{"id": 11, "symbol": {"en": "btc"}}]}
        )
    )
    result = await _call(server, "ramzinex_get_currencies", {})
    assert route.called
    assert result["data"][0]["id"] == 11


@respx.mock
async def test_get_networks_with_filters(server) -> None:
    route = respx.get(f"{V1}/networks").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    result = await _call(
        server,
        "ramzinex_get_networks",
        {"currency_id": 11, "withdraw": True, "deposit": False},
    )
    assert route.called
    sent = str(route.calls.last.request.url)
    assert "currency_id=11" in sent
    assert "withdraw=1" in sent
    assert "deposit=0" in sent
    assert "data" in result


@respx.mock
async def test_get_networks_no_filters(server) -> None:
    route = respx.get(f"{V1}/networks").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    await _call(server, "ramzinex_get_networks", {})
    assert route.called
    assert "?" not in str(route.calls.last.request.url)


@respx.mock
async def test_public_tools_send_no_bearer(server) -> None:
    route = respx.get(f"{V1}/pairs").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    await _call(server, "ramzinex_get_pairs", {})
    assert "Authorization" not in route.calls.last.request.headers


@respx.mock
async def test_market_tool_surfaces_api_error(server) -> None:
    respx.get(f"{V1}/pairs/999").mock(
        return_value=httpx.Response(404, json={"error": "not found"})
    )
    result = await _call(server, "ramzinex_get_pair", {"pair_id": 999})
    assert result["error_type"] == "api_error"
    assert result["status_code"] == 404
