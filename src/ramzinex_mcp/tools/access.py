from __future__ import annotations
from typing import Any

from mcp.server.fastmcp import FastMCP

from ..client import RamzinexClient
from ..guardrails import ensure_str_list, validate_flag, validate_id
from ._base import run_with_client
from ._exec import as_dict, build_body

_API_KEY = "auth/api_key"


def register(mcp: FastMCP) -> None:
    """Register the API-key access-management tools on ``mcp``."""

    @mcp.tool()
    async def ramzinex_edit_general_access(
        address_free: int,
        alert: int,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Update the account-wide API-key general access — WARNING: account control.

        Persian purpose: ویرایش دسترسی عمومی کلید API. Requires configured
        credentials AND ``account_control=true`` (and ``read_only=false``) on the
        instance; otherwise it returns
        ``{"error": "account_control_disabled", ...}`` without contacting the API.
        Maps to ``POST
        /exchange/api/{ver}/exchange/auth/api_key/editGeneralAccess`` with body
        ``{addressFree, alert}``. This changes security-sensitive access settings
        for your API keys.

        Args:
            address_free: 0 or 1 — whether withdrawals to any (non-whitelisted)
                address are allowed.
            alert: 0 or 1 — whether access-change alerts are enabled.
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            body = build_body(
                addressFree=validate_flag(address_free, field="address_free"),
                alert=validate_flag(alert, field="alert"),
            )
            return as_dict(
                await client.post_json(
                    client.exchange_path(f"{_API_KEY}/editGeneralAccess"),
                    private=True,
                    json=body,
                )
            )

        return await run_with_client(
            instance, _call, require_account_control=True
        )

    @mcp.tool()
    async def ramzinex_edit_private_access(
        api_key_id: int,
        withdraw: int,
        trade: int,
        cancel: int,
        excel: int,
        ip_free: int,
        ips: list[str] | None = None,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Update per-key API access permissions — WARNING: account control.

        Persian purpose: ویرایش دسترسی اختصاصی یک کلید API. Requires configured
        credentials AND ``account_control=true`` (and ``read_only=false``) on the
        instance; otherwise it returns
        ``{"error": "account_control_disabled", ...}`` without contacting the API.
        Maps to ``POST
        /exchange/api/{ver}/exchange/auth/api_key/editPrivateAccess`` with body
        ``{api_key_id, withdraw, trade, cancel, excel, ipFree, ips}``. This changes
        what one specific API key may do.

        Args:
            api_key_id: Numeric id of the API key to edit.
            withdraw: 0 or 1 — allow withdrawals with this key.
            trade: 0 or 1 — allow placing orders with this key.
            cancel: 0 or 1 — allow cancelling orders with this key.
            excel: 0 or 1 — allow Excel/report export with this key.
            ip_free: 0 or 1 — when 1, the key works from any IP (no IP allowlist).
            ips: Optional list of allowed IPs (used when ip_free is 0).
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            clean_ips = (
                ensure_str_list(ips, field="ips") if ips is not None else None
            )
            body = build_body(
                api_key_id=validate_id(api_key_id, field="api_key_id"),
                withdraw=validate_flag(withdraw, field="withdraw"),
                trade=validate_flag(trade, field="trade"),
                cancel=validate_flag(cancel, field="cancel"),
                excel=validate_flag(excel, field="excel"),
                ipFree=validate_flag(ip_free, field="ip_free"),
                ips=clean_ips,
            )
            return as_dict(
                await client.post_json(
                    client.exchange_path(f"{_API_KEY}/editPrivateAccess"),
                    private=True,
                    json=body,
                )
            )

        return await run_with_client(
            instance, _call, require_account_control=True
        )
