"""Tests for the private rewards/commissions tools (mocked private endpoints)."""

from __future__ import annotations

import httpx
import pytest
import respx

from ramzinex_mcp.server import build_server

from .conftest import structured

PRIVATE = "https://private.ramzinex.test"
ME = f"{PRIVATE}/exchange/api/v1.0/exchange/users/me"


@pytest.fixture
def server(set_instance):
    set_instance("default", api_token="tok", default=True)
    return build_server()


async def _call(server, name: str, args: dict) -> dict:
    return structured(await server.call_tool(name, args))


@respx.mock
async def test_get_rewards(server) -> None:
    route = respx.get(f"{ME}/rewards").mock(
        return_value=httpx.Response(200, json={"data": [{"id": 1}]})
    )
    result = await _call(server, "ramzinex_get_rewards", {})
    assert route.called
    assert route.calls.last.request.headers["Authorization2"] == "Bearer tok"
    assert result["data"][0]["id"] == 1


@respx.mock
async def test_get_commissions(server) -> None:
    route = respx.get(f"{ME}/commissions").mock(
        return_value=httpx.Response(200, json={"data": [{"fee": 0.1}]})
    )
    result = await _call(server, "ramzinex_get_commissions", {})
    assert route.called
    assert result["data"][0]["fee"] == 0.1


async def test_rewards_without_token_errors(set_instance) -> None:
    set_instance("default", default=True)
    server = build_server()
    result = await _call(server, "ramzinex_get_rewards", {})
    assert result["error_type"] == "api_error"
    assert "api_token" in result["error"]
