from __future__ import annotations

from ramzinex_mcp import catalog
from ramzinex_mcp.server import build_server

from .conftest import structured

CATALOG_NAMES = {t["name"] for t in catalog.TOOLS}


def test_catalog_service_metadata() -> None:
    assert catalog.SERVICE["name"] == "Ramzinex"
    assert catalog.SERVICE["persian_name"] == "رمزینکس"
    assert catalog.SERVICE["public_base_url"] == "https://publicapi.ramzinex.com"
    assert catalog.SERVICE["private_base_url"] == "https://ramzinex.com"
    assert "Bearer" in catalog.SERVICE["auth"]


async def test_catalog_matches_registered_tools() -> None:
    tools = await build_server().list_tools()
    assert {t.name for t in tools} == CATALOG_NAMES


def test_catalog_covers_full_surface() -> None:
    assert len(CATALOG_NAMES) == 45
    for required in (
        "ramzinex_get_pairs",
        "ramzinex_get_orderbook",
        "ramzinex_get_orderbook_buys",
        "ramzinex_get_orderbook_sells",
        "ramzinex_get_market_buy_price",
        "ramzinex_get_market_sell_price",
        "ramzinex_authenticate",
        "ramzinex_edit_general_access",
        "ramzinex_edit_private_access",
        "ramzinex_place_limit_order",
        "ramzinex_place_market_order",
        "ramzinex_cancel_order",
        "ramzinex_get_funds",
        "ramzinex_get_currency_fund",
        "ramzinex_get_rial_equivalent",
        "ramzinex_get_usdt_equivalent",
        "ramzinex_get_addresses",
        "ramzinex_allocate_address",
        "ramzinex_refresh_deposits",
        "ramzinex_get_currency_withdraws",
        "ramzinex_get_withdraw",
        "ramzinex_submit_withdraw",
        "ramzinex_confirm_withdraw",
        "ramzinex_get_rewards",
        "ramzinex_get_commissions",
    ):
        assert required in CATALOG_NAMES


def test_catalog_marks_trading_and_auth() -> None:
    for name in (
        "ramzinex_place_limit_order",
        "ramzinex_place_market_order",
        "ramzinex_cancel_order",
    ):
        tool = catalog.tool_by_name(name)
        assert tool is not None
        assert tool["trading"] is True
        assert tool["auth"] is True
    pairs = catalog.tool_by_name("ramzinex_get_pairs")
    assert pairs["auth"] is False
    assert pairs["base"] == "public"


def test_catalog_marks_account_control() -> None:
    for name in (
        "ramzinex_edit_general_access",
        "ramzinex_edit_private_access",
    ):
        tool = catalog.tool_by_name(name)
        assert tool is not None
        assert tool["account_control"] is True
        assert tool["auth"] is True
        assert tool["trading"] is False
        assert tool["withdrawal"] is False


def test_catalog_source_field() -> None:
    best_effort = {
        t["name"] for t in catalog.TOOLS if t["source"] == "best-effort"
    }
    assert best_effort == {
        "ramzinex_allocate_address",
        "ramzinex_get_rewards",
        "ramzinex_get_commissions",
    }
    for tool in catalog.TOOLS:
        assert tool["source"] in ("postman", "best-effort")
    allocate = catalog.tool_by_name("ramzinex_allocate_address")
    assert allocate["withdrawal"] is True


def test_catalog_tool_by_name() -> None:
    tool = catalog.tool_by_name("ramzinex_get_pair")
    assert tool is not None
    assert tool["endpoint"] == "/exchange/api/v1.0/exchange/pairs/{pair_id}"
    assert catalog.tool_by_name("nope") is None


async def test_docs_tool_overview() -> None:
    result = structured(await build_server().call_tool("ramzinex_docs", {}))
    assert result["service"]["name"] == "Ramzinex"
    assert "ramzinex.com/exchange/apidocs" in result["docs_url"]
    names = {t["name"] for t in result["tools"]}
    assert names == CATALOG_NAMES


async def test_docs_tool_single_topic() -> None:
    result = structured(
        await build_server().call_tool(
            "ramzinex_docs", {"topic": "ramzinex_get_pairs"}
        )
    )
    assert result["tool"]["name"] == "ramzinex_get_pairs"
    assert "apidocs" in result["docs_url"]


async def test_docs_tool_unknown_topic() -> None:
    result = structured(
        await build_server().call_tool("ramzinex_docs", {"topic": "zzz-nope"})
    )
    assert result["error_type"] == "validation_error"
    assert "zzz-nope" in result["error"]


async def test_list_instances_hides_token(set_instance) -> None:
    set_instance(
        "bot", api_token="super-secret-token", enable_trading=True, default=True
    )
    set_instance("personal", api_token="another-secret")
    result = structured(await build_server().call_tool("list_instances", {}))
    assert result["default_instance"] == "bot"
    flat = repr(result)
    assert "super-secret-token" not in flat
    assert "another-secret" not in flat
    by_name = {i["name"]: i for i in result["instances"]}
    assert by_name["bot"]["has_credentials"] is True
    assert by_name["bot"]["auth_method"] == "api_token"
    assert by_name["bot"]["enable_trading"] is True
    assert by_name["personal"]["enable_trading"] is False
    assert by_name["bot"]["enable_withdrawals"] is False
    assert by_name["bot"]["account_control"] is False
    assert by_name["bot"]["account_control_allowed"] is False
    assert by_name["bot"]["read_only"] is False
    assert by_name["bot"]["auth_header_name"] == "Authorization2"
    assert "api_token" not in by_name["bot"]
    assert "api_key" not in by_name["bot"]
    assert "secret" not in by_name["bot"]


async def test_healthcheck_reports_reachable(set_instance, respx_mock) -> None:
    import httpx

    set_instance("default", default=True)
    respx_mock.get(
        "https://publicapi.ramzinex.test/exchange/api/v1.0/exchange/pairs"
    ).mock(return_value=httpx.Response(200, json={"data": [1, 2, 3]}))
    result = structured(await build_server().call_tool("healthcheck", {}))
    assert result["reachable"] is True
    assert result["pairs_count"] == 3


async def test_list_instances_reports_api_key_method(set_instance) -> None:
    set_instance(
        "bot",
        api_key="MYKEY",
        secret="MYSECRET",
        enable_trading=True,
        default=True,
    )
    result = structured(await build_server().call_tool("list_instances", {}))
    flat = repr(result)
    assert "MYKEY" not in flat
    assert "MYSECRET" not in flat
    assert not {
        k for inst in result["instances"] for k in inst
    } & {"api_key", "secret", "api_token"}
    by_name = {i["name"]: i for i in result["instances"]}
    assert by_name["bot"]["auth_method"] == "api_key"
    assert by_name["bot"]["has_credentials"] is True


async def test_authenticate_tool_runs_login_flow(set_instance, respx_mock) -> None:
    import httpx

    from ramzinex_mcp.client import _clear_token_cache

    _clear_token_cache()
    set_instance("bot", api_key="k", secret="s", default=True)
    respx_mock.post(
        "https://private.ramzinex.test/exchange/api/v1.0/exchange/"
        "auth/api_key/getToken"
    ).mock(return_value=httpx.Response(200, json={"data": {"token": "tkn"}}))
    result = structured(await build_server().call_tool("ramzinex_authenticate", {}))
    assert result["authenticated"] is True
    assert result["method"] == "api_key"
    assert "tkn" not in repr(result)
    _clear_token_cache()


async def test_authenticate_tool_without_credentials_errors(set_instance) -> None:
    set_instance("default", default=True)
    result = structured(await build_server().call_tool("ramzinex_authenticate", {}))
    assert result["error_type"] == "api_error"
