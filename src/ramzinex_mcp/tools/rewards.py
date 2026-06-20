from __future__ import annotations
from typing import Any
from mcp.server.fastmcp import FastMCP

from ..client import RamzinexClient
from ._base import run_with_client
from ._exec import as_dict

_ME = "users/me"


def register(mcp: FastMCP) -> None:
    """Register the rewards/commissions tools on ``mcp``."""

    @mcp.tool()
    async def ramzinex_get_rewards(instance: str | None = None) -> dict[str, Any]:
        """List reward / cashback entries (read-only).

        Persian purpose: فهرست پاداش‌ها و کش‌بک‌ها. Requires configured
        credentials.

        BEST-EFFORT PATH — confirm against the Ramzinex panel/Postman. The pasted
        Postman collection has a rewards/commissions section but did not include
        the exact URL; this tool implements ``GET
        /exchange/api/{ver}/exchange/users/me/rewards`` as a documented
        assumption.

        Args:
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_ME}/rewards"), private=True
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_commissions(
        instance: str | None = None,
    ) -> dict[str, Any]:
        """List commission / fee history (read-only).

        Persian purpose: تاریخچه کمیسیون‌ها و کارمزدها. Requires configured
        credentials.

        BEST-EFFORT PATH — confirm against the Ramzinex panel/Postman. The pasted
        Postman collection has a rewards/commissions section but did not include
        the exact URL; this tool implements ``GET
        /exchange/api/{ver}/exchange/users/me/commissions`` as a documented
        assumption.

        Args:
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_ME}/commissions"), private=True
                )
            )

        return await run_with_client(instance, _call)
