from __future__ import annotations
from typing import Any
from mcp.server.fastmcp import FastMCP

from ..client import RamzinexClient
from ..guardrails import validate_id
from ._base import run_with_client
from ._exec import as_dict

_FUNDS = "users/me/funds"


def register(mcp: FastMCP) -> None:
    """Register all private funds tools on ``mcp``."""

    @mcp.tool()
    async def ramzinex_get_funds(instance: str | None = None) -> dict[str, Any]:
        """Get full balance details for all currencies (read-only).

        Persian purpose: جزئیات دارایی کاربر برای همه ارزها. Requires configured
        credentials. Maps to
        ``GET /exchange/api/{ver}/exchange/users/me/funds/details``.

        Args:
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_FUNDS}/details"), private=True
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_currency_fund(
        currency_id: int,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get balance details for one currency (read-only).

        Persian purpose: جزئیات دارایی کاربر برای یک ارز مشخص. Requires
        configured credentials. Maps to ``GET
        /exchange/api/{ver}/exchange/users/me/funds/details/currency/{currency_id}``.

        Args:
            currency_id: Numeric id of the currency (from
                ``ramzinex_get_currencies``).
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            cid = validate_id(currency_id, field="currency_id")
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_FUNDS}/details/currency/{cid}"),
                    private=True,
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_balance_summary(
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get the account balance summary (read-only).

        Persian purpose: خلاصه دارایی کاربر. Requires configured credentials.
        Maps to ``GET
        /exchange/api/{ver}/exchange/users/me/funds/summaryDesktop``.

        Args:
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_FUNDS}/summaryDesktop"), private=True
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_total_balance(
        currency_id: int,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get the total balance for one currency (read-only).

        Persian purpose: موجودی کل کاربر برای یک ارز مشخص. Requires configured
        credentials. Maps to ``GET
        /exchange/api/{ver}/exchange/users/me/funds/total/currency/{currency_id}``.

        Args:
            currency_id: Numeric id of the currency (from
                ``ramzinex_get_currencies``).
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            cid = validate_id(currency_id, field="currency_id")
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_FUNDS}/total/currency/{cid}"),
                    private=True,
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_available_balance(
        currency_id: int,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get the available (free) balance for one currency (read-only).

        Persian purpose: موجودی در دسترس کاربر برای یک ارز مشخص. Requires
        configured credentials. Maps to ``GET
        /exchange/api/{ver}/exchange/users/me/funds/available/currency/{currency_id}``.

        Args:
            currency_id: Numeric id of the currency.
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            cid = validate_id(currency_id, field="currency_id")
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_FUNDS}/available/currency/{cid}"),
                    private=True,
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_in_orders_balance(
        currency_id: int,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get the in-orders (locked) balance for one currency (read-only).

        Persian purpose: موجودی درگیر در سفارش‌های کاربر برای یک ارز. Requires
        configured credentials. Maps to ``GET
        /exchange/api/{ver}/exchange/users/me/funds/in_orders/currency/{currency_id}``.

        Args:
            currency_id: Numeric id of the currency.
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            cid = validate_id(currency_id, field="currency_id")
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_FUNDS}/in_orders/currency/{cid}"),
                    private=True,
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_rial_equivalent(
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get the total account value expressed in Iranian Rial (read-only).

        Persian purpose: ارزش کل دارایی به ریال. Requires configured
        credentials. Maps to ``GET
        /exchange/api/{ver}/exchange/users/me/funds/rial_equivalent``.

        Args:
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_FUNDS}/rial_equivalent"), private=True
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_usdt_equivalent(
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get the total account value expressed in USDT (read-only).

        Persian purpose: ارزش کل دارایی به تتر. Requires configured credentials.
        Maps to ``GET
        /exchange/api/{ver}/exchange/users/me/funds/usdt_equivalent``.

        Args:
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_FUNDS}/usdt_equivalent"), private=True
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_refresh_funds(
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Ask the backend to refresh / recompute balances (read-only effect).

        Persian purpose: به‌روزرسانی دارایی‌ها. Requires configured credentials.
        This does NOT move funds; it recomputes the cached balances. Maps to
        ``POST /exchange/api/{ver}/exchange/users/me/funds/refresh``.

        Args:
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            return as_dict(
                await client.post_json(
                    client.exchange_path(f"{_FUNDS}/refresh"), private=True
                )
            )

        return await run_with_client(instance, _call)
