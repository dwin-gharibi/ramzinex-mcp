"""Tests for the private funds/balance tools (mocked private endpoints)."""

from __future__ import annotations

import httpx
import pytest
import respx

from ramzinex_mcp.server import build_server

from .conftest import structured

PRIVATE = "https://private.ramzinex.test"
FUNDS = f"{PRIVATE}/exchange/api/v1.0/exchange/users/me/funds"


@pytest.fixture
def server(set_instance):
    set_instance("default", api_token="tok", default=True)
    return build_server()


async def _call(server, name: str, args: dict) -> dict:
    return structured(await server.call_tool(name, args))


@respx.mock
async def test_get_funds(server) -> None:
    route = respx.get(f"{FUNDS}/details").mock(
        return_value=httpx.Response(200, json={"data": [{"currency": "btc"}]})
    )
    result = await _call(server, "ramzinex_get_funds", {})
    assert route.called
    assert route.calls.last.request.headers["Authorization2"] == "Bearer tok"
    assert result["data"][0]["currency"] == "btc"


@respx.mock
async def test_get_balance_summary(server) -> None:
    route = respx.get(f"{FUNDS}/summaryDesktop").mock(
        return_value=httpx.Response(200, json={"data": {"total": 100}})
    )
    result = await _call(server, "ramzinex_get_balance_summary", {})
    assert route.called
    assert result["data"]["total"] == 100


@respx.mock
async def test_get_total_balance(server) -> None:
    route = respx.get(f"{FUNDS}/total/currency/11").mock(
        return_value=httpx.Response(200, json={"data": 1.5})
    )
    result = await _call(server, "ramzinex_get_total_balance", {"currency_id": 11})
    assert route.called
    assert result["data"] == 1.5


@respx.mock
async def test_get_available_balance(server) -> None:
    route = respx.get(f"{FUNDS}/available/currency/11").mock(
        return_value=httpx.Response(200, json={"data": 0.5})
    )
    result = await _call(
        server, "ramzinex_get_available_balance", {"currency_id": 11}
    )
    assert route.called
    assert result["data"] == 0.5


@respx.mock
async def test_get_in_orders_balance(server) -> None:
    route = respx.get(f"{FUNDS}/in_orders/currency/11").mock(
        return_value=httpx.Response(200, json={"data": 1.0})
    )
    result = await _call(
        server, "ramzinex_get_in_orders_balance", {"currency_id": 11}
    )
    assert route.called
    assert result["data"] == 1.0


@respx.mock
async def test_get_currency_fund(server) -> None:
    route = respx.get(f"{FUNDS}/details/currency/11").mock(
        return_value=httpx.Response(200, json={"data": {"currency_id": 11}})
    )
    result = await _call(server, "ramzinex_get_currency_fund", {"currency_id": 11})
    assert route.called
    assert result["data"]["currency_id"] == 11


@respx.mock
async def test_get_rial_equivalent(server) -> None:
    route = respx.get(f"{FUNDS}/rial_equivalent").mock(
        return_value=httpx.Response(200, json={"data": {"rial": 1000}})
    )
    result = await _call(server, "ramzinex_get_rial_equivalent", {})
    assert route.called
    assert result["data"]["rial"] == 1000


@respx.mock
async def test_get_usdt_equivalent(server) -> None:
    route = respx.get(f"{FUNDS}/usdt_equivalent").mock(
        return_value=httpx.Response(200, json={"data": {"usdt": 12.5}})
    )
    result = await _call(server, "ramzinex_get_usdt_equivalent", {})
    assert route.called
    assert result["data"]["usdt"] == 12.5


@respx.mock
async def test_refresh_funds_posts(server) -> None:
    route = respx.post(f"{FUNDS}/refresh").mock(
        return_value=httpx.Response(200, json={"status": 0})
    )
    result = await _call(server, "ramzinex_refresh_funds", {})
    assert route.called
    assert result["status"] == 0


async def test_funds_without_token_errors(set_instance) -> None:
    set_instance("default", default=True)
    server = build_server()
    result = await _call(server, "ramzinex_get_funds", {})
    assert result["error_type"] == "api_error"
    assert "api_token" in result["error"]


async def test_get_total_balance_bad_currency(server) -> None:
    result = await _call(
        server, "ramzinex_get_total_balance", {"currency_id": -1}
    )
    assert result["error_type"] == "validation_error"
