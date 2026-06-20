from __future__ import annotations

import json

import httpx
import pytest
import respx

from ramzinex_mcp.guardrails import (
    ACCOUNT_CONTROL_DISABLED_PAYLOAD,
    TRADING_DISABLED_PAYLOAD,
    WITHDRAWALS_DISABLED_PAYLOAD,
    AccountControlDisabledError,
    TradingDisabledError,
    WithdrawalsDisabledError,
    ensure_account_control_enabled,
    ensure_trading_enabled,
    ensure_withdrawals_enabled,
)
from ramzinex_mcp.server import build_server

from .conftest import structured

PRIVATE = "https://private.ramzinex.test"
ME = f"{PRIVATE}/exchange/api/v1.0/exchange/users/me"
ORDERS = f"{ME}/orders"
FUNDS = f"{ME}/funds"

GATED_CALLS = [
    (
        "ramzinex_place_limit_order",
        {"pair_id": 2, "amount": 1, "price": 1000, "type": "buy"},
        f"{ORDERS}/limit",
    ),
    (
        "ramzinex_place_market_order",
        {"pair_id": 2, "amount": 1, "type": "buy"},
        f"{ORDERS}/market",
    ),
    ("ramzinex_cancel_order", {"order_id": 42}, f"{ORDERS}/42/cancel"),
]


async def _call(server, name: str, args: dict) -> dict:
    return structured(await server.call_tool(name, args))


def test_ensure_trading_enabled_raises_when_off() -> None:
    class _Cfg:
        enable_trading = False

    with pytest.raises(TradingDisabledError):
        ensure_trading_enabled(_Cfg())


def test_ensure_trading_enabled_passes_when_on() -> None:
    class _Cfg:
        enable_trading = True

    ensure_trading_enabled(_Cfg())


@pytest.mark.parametrize("name,args,url", GATED_CALLS)
@respx.mock
async def test_gated_tool_refuses_when_trading_disabled(
    set_instance, name, args, url
) -> None:
    set_instance("default", api_token="tok", enable_trading=False, default=True)
    server = build_server()

    route = respx.post(url).mock(return_value=httpx.Response(200, json={"data": {}}))

    result = await _call(server, name, args)

    assert result == TRADING_DISABLED_PAYLOAD
    assert result["error"] == "trading_disabled"
    assert "enable_trading=true" in result["message"]
    assert not route.called


@pytest.mark.parametrize("name,args,url", GATED_CALLS)
@respx.mock
async def test_gated_tool_refuses_even_without_token(
    set_instance, name, args, url
) -> None:
    set_instance("default", enable_trading=False, default=True)
    server = build_server()

    route = respx.post(url).mock(return_value=httpx.Response(200, json={}))

    result = await _call(server, name, args)
    assert result["error"] == "trading_disabled"
    assert not route.called


@pytest.mark.parametrize("name,args,url", GATED_CALLS)
@respx.mock
async def test_gated_tool_allowed_when_trading_enabled(
    set_instance, name, args, url
) -> None:
    set_instance("default", api_token="tok", enable_trading=True, default=True)
    server = build_server()

    route = respx.post(url).mock(
        return_value=httpx.Response(200, json={"data": {"ok": True}})
    )

    result = await _call(server, name, args)

    assert route.called
    assert route.calls.last.request.headers["Authorization2"] == "Bearer tok"
    assert result.get("data", {}).get("ok") is True


@respx.mock
async def test_read_only_tool_works_with_trading_disabled(set_instance) -> None:
    set_instance("default", api_token="tok", enable_trading=False, default=True)
    server = build_server()

    route = respx.get(
        f"{PRIVATE}/exchange/api/v1.0/exchange/users/me/funds/details"
    ).mock(return_value=httpx.Response(200, json={"data": {}}))

    result = await _call(server, "ramzinex_get_funds", {})
    assert route.called
    assert "data" in result
    assert "error" not in result


@respx.mock
async def test_trading_refusal_is_per_instance(set_instance) -> None:
    set_instance("personal", api_token="p", enable_trading=False, default=True)
    set_instance("bot", api_token="b", enable_trading=True)
    server = build_server()

    route = respx.post(f"{ORDERS}/limit").mock(
        return_value=httpx.Response(200, json={"data": {"id": 1}})
    )
    args = {"pair_id": 2, "amount": 1, "price": 1000, "type": "buy"}

    refused = await _call(server, "ramzinex_place_limit_order", args)
    assert refused["error"] == "trading_disabled"
    assert not route.called

    allowed = await _call(
        server, "ramzinex_place_limit_order", {**args, "instance": "bot"}
    )
    assert route.called
    assert allowed["data"]["id"] == 1


def test_ensure_trading_enabled_blocked_by_read_only() -> None:
    class _Cfg:
        def trading_allowed(self) -> bool:
            return False

    with pytest.raises(TradingDisabledError):
        ensure_trading_enabled(_Cfg())


@respx.mock
async def test_read_only_blocks_trading_even_when_enabled(set_instance) -> None:
    set_instance(
        "default",
        api_token="tok",
        enable_trading=True,
        read_only=True,
        default=True,
    )
    server = build_server()
    route = respx.post(f"{ORDERS}/limit").mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    result = await _call(
        server,
        "ramzinex_place_limit_order",
        {"pair_id": 2, "amount": 1, "price": 1000, "type": "buy"},
    )
    assert result["error"] == "trading_disabled"
    assert not route.called


def test_ensure_withdrawals_enabled_raises_when_off() -> None:
    class _Cfg:
        def withdrawals_allowed(self) -> bool:
            return False

    with pytest.raises(WithdrawalsDisabledError):
        ensure_withdrawals_enabled(_Cfg())


def test_ensure_withdrawals_enabled_passes_when_on() -> None:
    class _Cfg:
        def withdrawals_allowed(self) -> bool:
            return True

    ensure_withdrawals_enabled(_Cfg())

WITHDRAW_CALLS = [
    (
        "ramzinex_submit_withdraw",
        {
            "currency_id": 11,
            "amount": 1,
            "address": "0xabc",
            "network_id": 3,
        },
        f"{FUNDS}/withdraws/currency/11",
    ),
    (
        "ramzinex_confirm_withdraw",
        {"withdraw_id": 7, "code": "123456", "ga_code": "654321"},
        f"{FUNDS}/withdraws/7/verify",
    ),
]


@pytest.mark.parametrize("name,args,url", WITHDRAW_CALLS)
@respx.mock
async def test_withdraw_tool_refuses_when_disabled(
    set_instance, name, args, url
) -> None:
    set_instance(
        "default",
        api_token="tok",
        enable_trading=True,
        enable_withdrawals=False,
        default=True,
    )
    server = build_server()
    route = respx.post(url).mock(return_value=httpx.Response(200, json={"data": {}}))

    result = await _call(server, name, args)

    assert result == WITHDRAWALS_DISABLED_PAYLOAD
    assert result["error"] == "withdrawals_disabled"
    assert "enable_withdrawals=true" in result["message"]
    assert not route.called


@pytest.mark.parametrize("name,args,url", WITHDRAW_CALLS)
@respx.mock
async def test_withdraw_tool_allowed_when_enabled(
    set_instance, name, args, url
) -> None:
    set_instance(
        "default", api_token="tok", enable_withdrawals=True, default=True
    )
    server = build_server()
    route = respx.post(url).mock(
        return_value=httpx.Response(200, json={"data": {"ok": True}})
    )

    result = await _call(server, name, args)

    assert route.called
    assert route.calls.last.request.headers["Authorization2"] == "Bearer tok"
    assert result.get("data", {}).get("ok") is True


@respx.mock
async def test_read_only_blocks_withdrawals_even_when_enabled(set_instance) -> None:
    set_instance(
        "default",
        api_token="tok",
        enable_withdrawals=True,
        read_only=True,
        default=True,
    )
    server = build_server()
    route = respx.post(f"{FUNDS}/withdraws/currency/11").mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    result = await _call(
        server,
        "ramzinex_submit_withdraw",
        {"currency_id": 11, "amount": 1, "address": "0xabc", "network_id": 3},
    )
    assert result["error"] == "withdrawals_disabled"
    assert not route.called


@respx.mock
async def test_submit_withdraw_body_no_tag(set_instance) -> None:
    set_instance(
        "default", api_token="tok", enable_withdrawals=True, default=True
    )
    server = build_server()
    route = respx.post(f"{FUNDS}/withdraws/currency/11").mock(
        return_value=httpx.Response(200, json={"data": {"id": 5}})
    )
    await _call(
        server,
        "ramzinex_submit_withdraw",
        {"currency_id": 11, "amount": 2.5, "address": "addr", "network_id": 3},
    )
    body = json.loads(route.calls.last.request.content.decode())
    assert body["amount"] == 2.5
    assert body["address"] == "addr"
    assert body["network_id"] == 3
    assert body["no_tag"] is True
    assert "tag" not in body


@respx.mock
async def test_submit_withdraw_body_with_tag(set_instance) -> None:
    set_instance(
        "default", api_token="tok", enable_withdrawals=True, default=True
    )
    server = build_server()
    route = respx.post(f"{FUNDS}/withdraws/currency/11").mock(
        return_value=httpx.Response(200, json={"data": {"id": 6}})
    )
    await _call(
        server,
        "ramzinex_submit_withdraw",
        {
            "currency_id": 11,
            "amount": 1,
            "address": "addr",
            "network_id": 3,
            "tag": "memo-9",
        },
    )
    body = json.loads(route.calls.last.request.content.decode())
    assert body["tag"] == "memo-9"
    assert body["no_tag"] is False


@respx.mock
async def test_submit_withdraw_validates_inputs(set_instance) -> None:
    set_instance(
        "default", api_token="tok", enable_withdrawals=True, default=True
    )
    server = build_server()
    route = respx.post(f"{FUNDS}/withdraws/currency/11").mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    bad_addr = await _call(
        server,
        "ramzinex_submit_withdraw",
        {"currency_id": 11, "amount": 1, "address": "", "network_id": 3},
    )
    assert bad_addr["error_type"] == "validation_error"
    bad_net = await _call(
        server,
        "ramzinex_submit_withdraw",
        {"currency_id": 11, "amount": 1, "address": "a", "network_id": 0},
    )
    assert bad_net["error_type"] == "validation_error"
    assert not route.called


def test_ensure_account_control_enabled_raises_when_off() -> None:
    class _Cfg:
        def account_control_allowed(self) -> bool:
            return False

    with pytest.raises(AccountControlDisabledError):
        ensure_account_control_enabled(_Cfg())


def test_ensure_account_control_enabled_passes_when_on() -> None:
    class _Cfg:
        def account_control_allowed(self) -> bool:
            return True

    ensure_account_control_enabled(_Cfg())


def test_ensure_account_control_duck_typed_flag() -> None:
    class _On:
        account_control = True
        read_only = False

    class _ReadOnly:
        account_control = True
        read_only = True

    ensure_account_control_enabled(_On())
    with pytest.raises(AccountControlDisabledError):
        ensure_account_control_enabled(_ReadOnly())


ACCESS_CALLS = [
    (
        "ramzinex_edit_general_access",
        {"address_free": 1, "alert": 1},
        f"{PRIVATE}/exchange/api/v1.0/exchange/auth/api_key/editGeneralAccess",
    ),
    (
        "ramzinex_edit_private_access",
        {
            "api_key_id": 5,
            "withdraw": 1,
            "trade": 1,
            "cancel": 1,
            "excel": 0,
            "ip_free": 1,
        },
        f"{PRIVATE}/exchange/api/v1.0/exchange/auth/api_key/editPrivateAccess",
    ),
]


@pytest.mark.parametrize("name,args,url", ACCESS_CALLS)
@respx.mock
async def test_access_tool_refuses_when_account_control_disabled(
    set_instance, name, args, url
) -> None:
    set_instance(
        "default",
        api_token="tok",
        enable_trading=True,
        enable_withdrawals=True,
        account_control=False,
        default=True,
    )
    server = build_server()
    route = respx.post(url).mock(return_value=httpx.Response(200, json={"data": {}}))

    result = await _call(server, name, args)

    assert result == ACCOUNT_CONTROL_DISABLED_PAYLOAD
    assert result["error"] == "account_control_disabled"
    assert "account_control=true" in result["message"]
    assert not route.called


@pytest.mark.parametrize("name,args,url", ACCESS_CALLS)
@respx.mock
async def test_access_tool_allowed_when_account_control_enabled(
    set_instance, name, args, url
) -> None:
    set_instance(
        "default", api_token="tok", account_control=True, default=True
    )
    server = build_server()
    route = respx.post(url).mock(
        return_value=httpx.Response(200, json={"data": {"ok": True}})
    )

    result = await _call(server, name, args)

    assert route.called
    assert route.calls.last.request.headers["Authorization2"] == "Bearer tok"
    assert result.get("data", {}).get("ok") is True


@respx.mock
async def test_edit_general_access_body_shape(set_instance) -> None:
    set_instance(
        "default", api_token="tok", account_control=True, default=True
    )
    server = build_server()
    url = f"{PRIVATE}/exchange/api/v1.0/exchange/auth/api_key/editGeneralAccess"
    route = respx.post(url).mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    await _call(
        server,
        "ramzinex_edit_general_access",
        {"address_free": 1, "alert": 0},
    )
    body = json.loads(route.calls.last.request.content.decode())
    assert body == {"addressFree": 1, "alert": 0}


@respx.mock
async def test_edit_private_access_body_shape(set_instance) -> None:
    set_instance(
        "default", api_token="tok", account_control=True, default=True
    )
    server = build_server()
    url = f"{PRIVATE}/exchange/api/v1.0/exchange/auth/api_key/editPrivateAccess"
    route = respx.post(url).mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    await _call(
        server,
        "ramzinex_edit_private_access",
        {
            "api_key_id": 9,
            "withdraw": 1,
            "trade": 0,
            "cancel": 1,
            "excel": 0,
            "ip_free": 0,
            "ips": ["1.2.3.4", " 5.6.7.8 "],
        },
    )
    body = json.loads(route.calls.last.request.content.decode())
    assert body["api_key_id"] == 9
    assert body["withdraw"] == 1
    assert body["trade"] == 0
    assert body["cancel"] == 1
    assert body["excel"] == 0
    assert body["ipFree"] == 0
    assert body["ips"] == ["1.2.3.4", "5.6.7.8"]


@respx.mock
async def test_edit_general_access_validates_flags(set_instance) -> None:
    set_instance(
        "default", api_token="tok", account_control=True, default=True
    )
    server = build_server()
    url = f"{PRIVATE}/exchange/api/v1.0/exchange/auth/api_key/editGeneralAccess"
    route = respx.post(url).mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    result = await _call(
        server,
        "ramzinex_edit_general_access",
        {"address_free": 2, "alert": 1},
    )
    assert result["error_type"] == "validation_error"
    assert not route.called


@respx.mock
async def test_read_only_blocks_account_control_even_when_enabled(
    set_instance,
) -> None:
    set_instance(
        "default",
        api_token="tok",
        account_control=True,
        read_only=True,
        default=True,
    )
    server = build_server()
    url = f"{PRIVATE}/exchange/api/v1.0/exchange/auth/api_key/editGeneralAccess"
    route = respx.post(url).mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    result = await _call(
        server,
        "ramzinex_edit_general_access",
        {"address_free": 1, "alert": 1},
    )
    assert result["error"] == "account_control_disabled"
    assert not route.called


@respx.mock
async def test_account_control_independent_of_trading_and_withdrawals(
    set_instance,
) -> None:
    set_instance(
        "default",
        api_token="tok",
        enable_trading=False,
        enable_withdrawals=False,
        account_control=True,
        default=True,
    )
    server = build_server()
    access_url = (
        f"{PRIVATE}/exchange/api/v1.0/exchange/auth/api_key/editGeneralAccess"
    )
    access_route = respx.post(access_url).mock(
        return_value=httpx.Response(200, json={"data": {"ok": True}})
    )
    order_route = respx.post(f"{ORDERS}/limit").mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    withdraw_route = respx.post(f"{FUNDS}/withdraws/currency/11").mock(
        return_value=httpx.Response(200, json={"data": {}})
    )

    access_ok = await _call(
        server,
        "ramzinex_edit_general_access",
        {"address_free": 1, "alert": 1},
    )
    assert access_route.called
    assert access_ok.get("data", {}).get("ok") is True

    refused_order = await _call(
        server,
        "ramzinex_place_limit_order",
        {"pair_id": 2, "amount": 1, "price": 1000, "type": "buy"},
    )
    assert refused_order["error"] == "trading_disabled"
    assert not order_route.called

    refused_withdraw = await _call(
        server,
        "ramzinex_submit_withdraw",
        {"currency_id": 11, "amount": 1, "address": "0xabc", "network_id": 3},
    )
    assert refused_withdraw["error"] == "withdrawals_disabled"
    assert not withdraw_route.called
