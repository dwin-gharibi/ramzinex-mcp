"""Tests for the private wallet tools (addresses, deposits, withdrawals)."""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from ramzinex_mcp.server import build_server

from .conftest import structured

PRIVATE = "https://private.ramzinex.test"
ME = f"{PRIVATE}/exchange/api/v1.0/exchange/users/me"
FUNDS = f"{ME}/funds"


@pytest.fixture
def server(set_instance):
    set_instance("default", api_token="tok", default=True)
    return build_server()


async def _call(server, name: str, args: dict) -> dict:
    return structured(await server.call_tool(name, args))


@respx.mock
async def test_get_addresses_posts_networks(server) -> None:
    route = respx.post(f"{ME}/addresses").mock(
        return_value=httpx.Response(200, json={"data": [{"address": "0xabc"}]})
    )
    result = await _call(
        server, "ramzinex_get_addresses", {"networks": ["ETH", "TRX"]}
    )
    assert route.called
    body = json.loads(route.calls.last.request.content.decode())
    assert body == {"networks": ["ETH", "TRX"]}
    assert result["data"][0]["address"] == "0xabc"


async def test_get_addresses_empty_networks_validation(server) -> None:
    result = await _call(server, "ramzinex_get_addresses", {"networks": []})
    assert result["error_type"] == "validation_error"


@respx.mock
async def test_get_deposits_pagination(server) -> None:
    route = respx.get(f"{FUNDS}/deposits").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    await _call(server, "ramzinex_get_deposits", {"limit": 5, "offset": 10})
    assert route.called
    sent = str(route.calls.last.request.url)
    assert "limit=5" in sent
    assert "offset=10" in sent


@respx.mock
async def test_get_currency_deposits(server) -> None:
    route = respx.get(f"{FUNDS}/deposits/currency/11").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    await _call(
        server,
        "ramzinex_get_currency_deposits",
        {"currency_id": 11, "limit": 3},
    )
    assert route.called
    assert "limit=3" in str(route.calls.last.request.url)


@respx.mock
async def test_get_deposit(server) -> None:
    route = respx.get(f"{FUNDS}/deposits/99").mock(
        return_value=httpx.Response(200, json={"data": {"id": 99}})
    )
    result = await _call(server, "ramzinex_get_deposit", {"deposit_id": 99})
    assert route.called
    assert result["data"]["id"] == 99


@respx.mock
async def test_get_withdraws_pagination(server) -> None:
    route = respx.get(f"{FUNDS}/withdraws").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    await _call(server, "ramzinex_get_withdraws", {"limit": 7, "offset": 2})
    assert route.called
    sent = str(route.calls.last.request.url)
    assert "limit=7" in sent
    assert "offset=2" in sent


@respx.mock
async def test_get_withdraw(server) -> None:
    route = respx.get(f"{FUNDS}/withdraws/55").mock(
        return_value=httpx.Response(200, json={"data": {"id": 55}})
    )
    result = await _call(server, "ramzinex_get_withdraw", {"withdraw_id": 55})
    assert route.called
    assert result["data"]["id"] == 55


@respx.mock
async def test_get_currency_withdraws(server) -> None:
    route = respx.get(f"{FUNDS}/withdraws/currency/11").mock(
        return_value=httpx.Response(200, json={"data": [{"id": 1}]})
    )
    result = await _call(
        server, "ramzinex_get_currency_withdraws", {"currency_id": 11}
    )
    assert route.called
    assert result["data"][0]["id"] == 1


@respx.mock
async def test_get_withdraws_currency_filter(server) -> None:
    route = respx.get(f"{FUNDS}/withdraws").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    await _call(server, "ramzinex_get_withdraws", {"currency_id": 11})
    assert route.called
    assert "currency_id=11" in str(route.calls.last.request.url)


@respx.mock
async def test_refresh_deposits_posts(server) -> None:
    route = respx.post(f"{FUNDS}/deposits/refresh/currency/11").mock(
        return_value=httpx.Response(200, json={"status": 0})
    )
    result = await _call(
        server, "ramzinex_refresh_deposits", {"currency_id": 11}
    )
    assert route.called
    assert result["status"] == 0


@respx.mock
async def test_wallet_tools_send_bearer(server) -> None:
    route = respx.get(f"{FUNDS}/deposits").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    await _call(server, "ramzinex_get_deposits", {})
    assert route.calls.last.request.headers["Authorization2"] == "Bearer tok"


@respx.mock
async def test_allocate_address_refuses_without_withdrawals(server) -> None:
    route = respx.post(f"{ME}/addresses/generate").mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    result = await _call(
        server, "ramzinex_allocate_address", {"network_id": 3, "currency_id": 11}
    )
    assert result["error"] == "withdrawals_disabled"
    assert not route.called


@respx.mock
async def test_allocate_address_allowed_with_withdrawals(set_instance) -> None:
    set_instance(
        "default", api_token="tok", enable_withdrawals=True, default=True
    )
    server = build_server()
    route = respx.post(f"{ME}/addresses/generate").mock(
        return_value=httpx.Response(200, json={"data": {"address": "0xnew"}})
    )
    result = await _call(
        server, "ramzinex_allocate_address", {"network_id": 3, "currency_id": 11}
    )
    assert route.called
    body = json.loads(route.calls.last.request.content.decode())
    assert body == {"network_id": 3, "currency_id": 11}
    assert result["data"]["address"] == "0xnew"


@respx.mock
async def test_allocate_address_without_currency(set_instance) -> None:
    set_instance(
        "default", api_token="tok", enable_withdrawals=True, default=True
    )
    server = build_server()
    route = respx.post(f"{ME}/addresses/generate").mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    await _call(server, "ramzinex_allocate_address", {"network_id": 3})
    body = json.loads(route.calls.last.request.content.decode())
    assert body == {"network_id": 3}


@respx.mock
async def test_allocate_address_validates_network(set_instance) -> None:
    set_instance(
        "default", api_token="tok", enable_withdrawals=True, default=True
    )
    server = build_server()
    route = respx.post(f"{ME}/addresses/generate").mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    result = await _call(server, "ramzinex_allocate_address", {"network_id": 0})
    assert result["error_type"] == "validation_error"
    assert not route.called
