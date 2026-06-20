from __future__ import annotations
from typing import Any
from mcp.server.fastmcp import FastMCP

from ..client import RamzinexClient
from ..guardrails import (
    MAX_LIMIT,
    MAX_OFFSET,
    clamp_int,
    ensure_id_list,
    validate_id,
    validate_order_type,
    validate_positive_number,
)
from ._base import run_with_client
from ._exec import as_dict, build_body, build_params

_ORDERS = "users/me/orders"


def register(mcp: FastMCP) -> None:
    """Register all private order tools on ``mcp``."""

    @mcp.tool()
    async def ramzinex_get_orders(
        limit: int = 200,
        offset: int = 0,
        types: list[int] | None = None,
        pairs: list[int] | None = None,
        currencies: list[int] | None = None,
        states: list[int] | None = None,
        is_buy: bool = False,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """List my orders, filterable and paginated (read-only).

        Persian purpose: فهرست سفارش‌های کاربر. Requires a configured API token.
        Maps to ``POST /exchange/api/v1.0/exchange/users/me/orders2`` with a JSON
        body of filters.

        Args:
            limit: Max number of orders to return (1-1000, default 200).
            offset: Number of orders to skip for pagination (default 0).
            types: Optional list of order-type ids to filter by.
            pairs: Optional list of pair ids to filter by.
            currencies: Optional list of currency ids to filter by.
            states: Optional list of order-state ids to filter by (e.g. open).
            is_buy: When true, return only buy orders (default false).
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            body = {
                "limit": clamp_int(limit, default=200, minimum=1, maximum=MAX_LIMIT),
                "offset": clamp_int(offset, default=0, minimum=0, maximum=MAX_OFFSET),
                "types": ensure_id_list(types, field="types"),
                "pairs": ensure_id_list(pairs, field="pairs"),
                "currencies": ensure_id_list(currencies, field="currencies"),
                "states": ensure_id_list(states, field="states"),
                "isBuy": bool(is_buy),
            }
            return as_dict(
                await client.post_json(
                    client.exchange_path(f"{_ORDERS}2"), private=True, json=body
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_order(
        order_id: int,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get one of my orders by id (read-only).

        Persian purpose: مشخصات یک سفارش مشخص. Requires a configured API token.
        Maps to ``GET /exchange/api/v1.0/exchange/users/me/orders2/{order_id}``.

        Args:
            order_id: Numeric id of the order to fetch.
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            oid = validate_id(order_id, field="order_id")
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_ORDERS}2/{oid}"), private=True
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_place_limit_order(
        pair_id: int,
        amount: float,
        price: float,
        type: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Place a LIMIT order — WARNING: this executes a REAL trade.

        Persian purpose: ثبت سفارش محدود (معامله واقعی). Requires a configured
        API token AND ``enable_trading=true`` on the instance; otherwise it
        returns ``{"error": "trading_disabled", ...}`` without contacting the
        API. Maps to ``POST
        /exchange/api/v1.0/exchange/users/me/orders/limit``.

        This places a buy or sell order at a fixed price using real funds in the
        selected account. Double-check the pair, side, amount, and price before
        calling.

        Args:
            pair_id: Numeric id of the pair to trade.
            amount: Order amount in the base currency (must be > 0).
            price: Limit price in the quote currency (must be > 0).
            type: Order side, ``buy`` or ``sell``.
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            body = build_body(
                pair_id=validate_id(pair_id, field="pair_id"),
                amount=validate_positive_number(amount, field="amount"),
                price=validate_positive_number(price, field="price"),
                type=validate_order_type(type),
            )
            return as_dict(
                await client.post_json(
                    client.exchange_path(f"{_ORDERS}/limit"),
                    private=True,
                    json=body,
                )
            )

        return await run_with_client(instance, _call, require_trading=True)

    @mcp.tool()
    async def ramzinex_place_market_order(
        pair_id: int,
        amount: float,
        type: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Place a MARKET order — WARNING: this executes a REAL trade.

        Persian purpose: ثبت سفارش بازار (معامله واقعی). Requires a configured
        API token AND ``enable_trading=true`` on the instance; otherwise it
        returns ``{"error": "trading_disabled", ...}`` without contacting the
        API. Maps to ``POST
        /exchange/api/v1.0/exchange/users/me/orders/market``.

        A market order fills immediately at the best available price using real
        funds — the executed price is not guaranteed. Double-check the pair,
        side, and amount before calling.

        Args:
            pair_id: Numeric id of the pair to trade.
            amount: Order amount in the base currency (must be > 0).
            type: Order side, ``buy`` or ``sell``.
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            body = build_body(
                pair_id=validate_id(pair_id, field="pair_id"),
                amount=validate_positive_number(amount, field="amount"),
                type=validate_order_type(type),
            )
            return as_dict(
                await client.post_json(
                    client.exchange_path(f"{_ORDERS}/market"),
                    private=True,
                    json=body,
                )
            )

        return await run_with_client(instance, _call, require_trading=True)

    @mcp.tool()
    async def ramzinex_cancel_order(
        order_id: int,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Cancel one of my open orders — WARNING: this changes account state.

        Persian purpose: لغو یک سفارش باز. Requires a configured API token AND
        ``enable_trading=true`` on the instance; otherwise it returns
        ``{"error": "trading_disabled", ...}`` without contacting the API. Maps
        to ``POST
        /exchange/api/v1.0/exchange/users/me/orders/{order_id}/cancel``.

        Args:
            order_id: Numeric id of the order to cancel.
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            oid = validate_id(order_id, field="order_id")
            return as_dict(
                await client.post_json(
                    client.exchange_path(f"{_ORDERS}/{oid}/cancel"), private=True
                )
            )

        return await run_with_client(instance, _call, require_trading=True)

    @mcp.tool()
    async def ramzinex_get_turnover(
        days: int = 30,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get my trading turnover over a number of days (read-only).

        Persian purpose: گردش معاملاتی کاربر. Requires a configured API token.
        Maps to ``GET /exchange/api/v1.0/exchange/users/me/orders/turnover``
        with ``readable=0``, ``days``, and ``pa=1``.

        Args:
            days: Look-back window in days (1-3650, default 30).
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            params = build_params(
                readable=0,
                days=clamp_int(days, default=30, minimum=1, maximum=3650),
                pa=1,
            )
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_ORDERS}/turnover"),
                    private=True,
                    params=params,
                )
            )

        return await run_with_client(instance, _call)
