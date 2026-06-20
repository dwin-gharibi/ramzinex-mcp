from __future__ import annotations
from ramzinex_mcp.server import build_server
from .conftest import structured


async def _call(server, name: str, args: dict) -> dict:
    return structured(await server.call_tool(name, args))


async def test_edit_general_access_without_credentials_errors(set_instance) -> None:
    set_instance("default", account_control=True, default=True)
    server = build_server()
    result = await _call(
        server,
        "ramzinex_edit_general_access",
        {"address_free": 1, "alert": 1},
    )
    assert result["error_type"] == "api_error"
    assert "api_token" in result["error"]


async def test_edit_private_access_without_credentials_errors(set_instance) -> None:
    set_instance("default", account_control=True, default=True)
    server = build_server()
    result = await _call(
        server,
        "ramzinex_edit_private_access",
        {
            "api_key_id": 1,
            "withdraw": 0,
            "trade": 0,
            "cancel": 0,
            "excel": 0,
            "ip_free": 1,
        },
    )
    assert result["error_type"] == "api_error"
    assert "api_token" in result["error"]
