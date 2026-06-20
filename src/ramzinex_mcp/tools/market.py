from __future__ import annotations
from typing import Any
from mcp.server.fastmcp import FastMCP

from ..client import RamzinexClient
from ..guardrails import validate_id, validate_positive_number
from ._base import run_with_client
from ._exec import as_dict, build_params


def register(mcp: FastMCP) -> None:
    """Register all public market-data tools on ``mcp``."""

    @mcp.tool()
    async def ramzinex_get_pairs(instance: str | None = None) -> dict[str, Any]:
        """List all Ramzinex market pairs with their 24h financials.

        Persian purpose: فهرست همه بازارها و آمار ۲۴ ساعته. Public, no auth.
        Maps to ``GET /exchange/api/{ver}/exchange/pairs``. Returns the full set
        of tradeable pairs with last price, buy/sell, and 24h volume data.

        Args:
            instance: Configured instance whose public base URL to use (default
                when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            return as_dict(await client.get_json(client.exchange_path("pairs")))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_pair(
        pair_id: int,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get a single Ramzinex market pair by its numeric id.

        Persian purpose: مشخصات یک بازار مشخص. Public, no auth. Maps to
        ``GET /exchange/api/{ver}/exchange/pairs/{pair_id}``.

        Args:
            pair_id: Numeric id of the pair (e.g. 2 for BTC/IRR). Discover ids
                with ``ramzinex_get_pairs``.
            instance: Configured instance whose public base URL to use (default
                when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            pid = validate_id(pair_id, field="pair_id")
            return as_dict(await client.get_json(client.exchange_path(f"pairs/{pid}")))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_orderbook(
        pair_id: int,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get the buy/sell orderbook for a single pair.

        Persian purpose: دفتر سفارش‌های خرید و فروش یک بازار. Public, no auth.
        Maps to
        ``GET /exchange/api/{ver}/exchange/orderbooks/{pair_id}/buys_sells``.

        Args:
            pair_id: Numeric id of the pair to fetch the orderbook for.
            instance: Configured instance whose public base URL to use (default
                when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            pid = validate_id(pair_id, field="pair_id")
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"orderbooks/{pid}/buys_sells")
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_all_orderbooks(
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get the orderbooks for all pairs at once.

        Persian purpose: دفتر سفارش‌های همه بازارها. Public, no auth. Maps to
        ``GET /exchange/api/{ver}/exchange/orderbooks/buys_sells``.

        Args:
            instance: Configured instance whose public base URL to use (default
                when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            return as_dict(
                await client.get_json(client.exchange_path("orderbooks/buys_sells"))
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_orderbook_buys(
        pair_id: int,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get only the BUY side of the orderbook for a pair.

        Persian purpose: سمت خرید دفتر سفارش‌های یک بازار. Public, no auth. Maps
        to ``GET /exchange/api/{ver}/exchange/orderbooks/{pair_id}/buys``.

        Args:
            pair_id: Numeric id of the pair to fetch buy orders for.
            instance: Configured instance whose public base URL to use (default
                when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            pid = validate_id(pair_id, field="pair_id")
            return as_dict(
                await client.get_json(client.exchange_path(f"orderbooks/{pid}/buys"))
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_orderbook_sells(
        pair_id: int,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get only the SELL side of the orderbook for a pair.

        Persian purpose: سمت فروش دفتر سفارش‌های یک بازار. Public, no auth. Maps
        to ``GET /exchange/api/{ver}/exchange/orderbooks/{pair_id}/sells``.

        Args:
            pair_id: Numeric id of the pair to fetch sell orders for.
            instance: Configured instance whose public base URL to use (default
                when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            pid = validate_id(pair_id, field="pair_id")
            return as_dict(
                await client.get_json(client.exchange_path(f"orderbooks/{pid}/sells"))
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_market_buy_price(
        pair_id: int,
        amount2: float,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Estimate the price to BUY for a given quote amount.

        Persian purpose: برآورد قیمت خرید برای مبلغ مشخص (ارز مظنه). Public, no
        auth. Maps to ``GET
        /exchange/api/{ver}/exchange/orderbooks/{pair_id}/market_buy_price`` with
        the ``amount2`` (quote-currency) query parameter.

        Args:
            pair_id: Numeric id of the pair.
            amount2: Amount in the quote currency (e.g. IRR/Toman) to spend
                buying. Must be greater than zero.
            instance: Configured instance whose public base URL to use (default
                when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            pid = validate_id(pair_id, field="pair_id")
            amt = validate_positive_number(amount2, field="amount2")
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"orderbooks/{pid}/market_buy_price"),
                    params={"amount2": amt},
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_market_sell_price(
        pair_id: int,
        amount: float,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Estimate the price to SELL for a given base amount.

        Persian purpose: برآورد قیمت فروش برای مقدار مشخص (ارز پایه). Public, no
        auth. Maps to ``GET
        /exchange/api/{ver}/exchange/orderbooks/{pair_id}/market_sell_price``
        with the ``amount`` (base-currency) query parameter.

        Args:
            pair_id: Numeric id of the pair.
            amount: Amount in the base currency to sell. Must be greater than
                zero.
            instance: Configured instance whose public base URL to use (default
                when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            pid = validate_id(pair_id, field="pair_id")
            amt = validate_positive_number(amount, field="amount")
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"orderbooks/{pid}/market_sell_price"),
                    params={"amount": amt},
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_prices(instance: str | None = None) -> dict[str, Any]:
        """Get the simple prices feed for all markets.

        Persian purpose: خوراک ساده قیمت‌ها. Public, no auth. Maps to
        ``GET /exchange/api/exchange/prices`` (note: this path omits the version
        segment).

        Args:
            instance: Configured instance whose public base URL to use (default
                when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            return as_dict(await client.get_json(client.prices_path))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_currencies(
        instance: str | None = None,
    ) -> dict[str, Any]:
        """List the currencies supported by Ramzinex.

        Persian purpose: فهرست ارزهای پشتیبانی‌شده. Public, no auth. Maps to
        ``GET /exchange/api/{ver}/exchange/currencies``.

        Args:
            instance: Configured instance whose public base URL to use (default
                when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            return as_dict(await client.get_json(client.exchange_path("currencies")))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_networks(
        currency_id: int | None = None,
        withdraw: bool | None = None,
        deposit: bool | None = None,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """List deposit/withdraw networks, optionally filtered.

        Persian purpose: شبکه‌های موجود برای واریز و برداشت. Public, no auth.
        Maps to ``GET /exchange/api/{ver}/exchange/networks`` with optional
        ``currency_id``, ``withdraw``, and ``deposit`` query filters.

        Args:
            currency_id: Restrict to one currency's networks (numeric id).
            withdraw: When set, filter to networks that support withdrawals.
            deposit: When set, filter to networks that support deposits.
            instance: Configured instance whose public base URL to use (default
                when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            cid = (
                validate_id(currency_id, field="currency_id")
                if currency_id is not None
                else None
            )
            params = build_params(
                currency_id=cid, withdraw=withdraw, deposit=deposit
            )
            return as_dict(
                await client.get_json(
                    client.exchange_path("networks"), params=params or None
                )
            )

        return await run_with_client(instance, _call)
