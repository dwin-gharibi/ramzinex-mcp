from __future__ import annotations
from typing import Any
from mcp.server.fastmcp import FastMCP

from ..client import RamzinexClient
from ..guardrails import (
    MAX_LIMIT,
    MAX_OFFSET,
    clamp_int,
    ensure_str_list,
    validate_id,
    validate_non_empty_string,
    validate_positive_number,
)
from ._base import run_with_client
from ._exec import as_dict, build_body, build_params

_ME = "users/me"
_FUNDS = f"{_ME}/funds"


def register(mcp: FastMCP) -> None:
    """Register all private wallet tools on ``mcp``."""

    @mcp.tool()
    async def ramzinex_get_addresses(
        networks: list[str],
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get my wallet addresses for the given networks (read-only).

        Persian purpose: آدرس‌های کیف پول کاربر برای شبکه‌های مشخص. Requires
        configured credentials. Maps to ``POST
        /exchange/api/{ver}/exchange/users/me/addresses`` with a body of
        ``{"networks": [...]}``.

        Args:
            networks: Non-empty list of network identifiers to fetch addresses
                for (discover them with ``ramzinex_get_networks``).
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            nets = ensure_str_list(networks, field="networks")
            return as_dict(
                await client.post_json(
                    client.exchange_path(f"{_ME}/addresses"),
                    private=True,
                    json={"networks": nets},
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_allocate_address(
        network_id: int,
        currency_id: int | None = None,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Allocate/generate a deposit address for the wallet — WARNING: wallet write.

        Persian purpose: تخصیص آدرس به کیف پول کاربر. Requires configured
        credentials AND ``enable_withdrawals=true`` (and ``read_only=false``) on
        the instance; otherwise it returns
        ``{"error": "withdrawals_disabled", ...}`` without contacting the API
        (creating a deposit address is a wallet-write action).

        BEST-EFFORT PATH — confirm against the Ramzinex panel/Postman. The pasted
        Postman collection did not include the exact URL for this endpoint; this
        tool implements ``POST
        /exchange/api/{ver}/exchange/users/me/addresses/generate`` with body
        ``{network_id, currency_id?}`` as a documented assumption.

        Args:
            network_id: Numeric id of the network to allocate an address on
                (must be > 0; discover via ``ramzinex_get_networks``).
            currency_id: Optional numeric currency id the address is for.
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            nid = validate_id(network_id, field="network_id", positive=True)
            cid = (
                validate_id(currency_id, field="currency_id")
                if currency_id is not None
                else None
            )
            body = build_body(network_id=nid, currency_id=cid)
            return as_dict(
                await client.post_json(
                    client.exchange_path(f"{_ME}/addresses/generate"),
                    private=True,
                    json=body,
                )
            )

        return await run_with_client(instance, _call, require_withdrawals=True)

    @mcp.tool()
    async def ramzinex_get_deposits(
        limit: int = 50,
        offset: int = 0,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """List my deposits, paginated (read-only).

        Persian purpose: فهرست واریزهای کاربر. Requires configured credentials.
        Maps to ``GET /exchange/api/{ver}/exchange/users/me/funds/deposits`` with
        ``limit`` and ``offset`` query params.

        Args:
            limit: Max number of deposits to return (1-1000, default 50).
            offset: Number of deposits to skip for pagination (default 0).
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            params = build_params(
                limit=clamp_int(limit, default=50, minimum=1, maximum=MAX_LIMIT),
                offset=clamp_int(offset, default=0, minimum=0, maximum=MAX_OFFSET),
            )
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_FUNDS}/deposits"),
                    private=True,
                    params=params,
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_currency_deposits(
        currency_id: int,
        limit: int = 50,
        offset: int = 0,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """List my deposits for one currency, paginated (read-only).

        Persian purpose: واریزهای کاربر برای یک ارز مشخص. Requires configured
        credentials. Maps to ``GET
        /exchange/api/{ver}/exchange/users/me/funds/deposits/currency/{currency_id}``
        with ``limit`` and ``offset`` query params.

        Args:
            currency_id: Numeric id of the currency to list deposits for.
            limit: Max number of deposits to return (1-1000, default 50).
            offset: Number of deposits to skip for pagination (default 0).
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            cid = validate_id(currency_id, field="currency_id")
            params = build_params(
                limit=clamp_int(limit, default=50, minimum=1, maximum=MAX_LIMIT),
                offset=clamp_int(offset, default=0, minimum=0, maximum=MAX_OFFSET),
            )
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_FUNDS}/deposits/currency/{cid}"),
                    private=True,
                    params=params,
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_deposit(
        deposit_id: int,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get one deposit by id (read-only).

        Persian purpose: مشخصات یک واریز مشخص. Requires configured credentials.
        Maps to ``GET
        /exchange/api/{ver}/exchange/users/me/funds/deposits/{deposit_id}``.

        Args:
            deposit_id: Numeric id of the deposit to fetch.
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            did = validate_id(deposit_id, field="deposit_id")
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_FUNDS}/deposits/{did}"), private=True
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_refresh_deposits(
        currency_id: int,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Ask the backend to refresh deposits for one currency (no money moved).

        Persian purpose: به‌روزرسانی واریزهای یک ارز. Requires configured
        credentials. This re-scans for incoming deposits; it does NOT move
        funds. Maps to ``POST
        /exchange/api/{ver}/exchange/users/me/funds/deposits/refresh/currency/{currency_id}``.

        Args:
            currency_id: Numeric id of the currency to refresh deposits for.
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            cid = validate_id(currency_id, field="currency_id")
            return as_dict(
                await client.post_json(
                    client.exchange_path(
                        f"{_FUNDS}/deposits/refresh/currency/{cid}"
                    ),
                    private=True,
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_withdraws(
        limit: int = 50,
        offset: int = 0,
        currency_id: int | None = None,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """List my withdrawals, paginated (read-only).

        Persian purpose: فهرست برداشت‌های کاربر. Requires configured credentials.
        Maps to ``GET /exchange/api/{ver}/exchange/users/me/funds/withdraws`` with
        ``limit``, ``offset``, and optional ``currency_id`` query params.

        Args:
            limit: Max number of withdrawals to return (1-1000, default 50).
            offset: Number of withdrawals to skip for pagination (default 0).
            currency_id: Optional currency id to filter withdrawals by.
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            cid = (
                validate_id(currency_id, field="currency_id")
                if currency_id is not None
                else None
            )
            params = build_params(
                limit=clamp_int(limit, default=50, minimum=1, maximum=MAX_LIMIT),
                offset=clamp_int(offset, default=0, minimum=0, maximum=MAX_OFFSET),
                currency_id=cid,
            )
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_FUNDS}/withdraws"),
                    private=True,
                    params=params,
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_currency_withdraws(
        currency_id: int,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """List my withdrawals for one currency (read-only).

        Persian purpose: برداشت‌های کاربر برای یک ارز مشخص. Requires configured
        credentials. Maps to ``GET
        /exchange/api/{ver}/exchange/users/me/funds/withdraws/currency/{currency_id}``.

        Args:
            currency_id: Numeric id of the currency to list withdrawals for.
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            cid = validate_id(currency_id, field="currency_id")
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_FUNDS}/withdraws/currency/{cid}"),
                    private=True,
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_get_withdraw(
        withdraw_id: int,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get one withdrawal by id (read-only).

        Persian purpose: مشخصات یک برداشت مشخص. Requires configured credentials.
        Maps to ``GET
        /exchange/api/{ver}/exchange/users/me/funds/withdraws/{withdraw_id}``.

        Args:
            withdraw_id: Numeric id of the withdrawal to fetch.
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            wid = validate_id(withdraw_id, field="withdraw_id")
            return as_dict(
                await client.get_json(
                    client.exchange_path(f"{_FUNDS}/withdraws/{wid}"), private=True
                )
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def ramzinex_submit_withdraw(
        currency_id: int,
        amount: float,
        address: str,
        network_id: int,
        tag: str | None = None,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Submit a withdrawal request — WARNING: this moves REAL funds.

        Persian purpose: ثبت درخواست برداشت (انتقال وجه واقعی). Requires
        configured credentials AND ``enable_withdrawals=true`` (and
        ``read_only=false``) on the instance; otherwise it returns
        ``{"error": "withdrawals_disabled", ...}`` without contacting the API.
        Maps to ``POST
        /exchange/api/{ver}/exchange/users/me/funds/withdraws/currency/{currency_id}``
        with body ``{amount, address, network_id, tag?, no_tag}``. ``no_tag`` is
        derived automatically (true when no ``tag`` is provided).

        Double-check the currency, network, address, and amount before calling —
        withdrawals are irreversible.

        Args:
            currency_id: Numeric id of the currency to withdraw.
            amount: Amount to withdraw (must be > 0).
            address: Destination wallet address (non-empty).
            network_id: Numeric id of the withdrawal network (must be > 0;
                discover via ``ramzinex_get_networks``).
            tag: Optional memo/tag/destination tag for networks that require it
                (e.g. XRP, TON). Omit for networks that do not.
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            cid = validate_id(currency_id, field="currency_id")
            amt = validate_positive_number(amount, field="amount")
            addr = validate_non_empty_string(address, field="address")
            nid = validate_id(network_id, field="network_id", positive=True)
            clean_tag = (
                validate_non_empty_string(tag, field="tag")
                if tag is not None
                else None
            )
            body = build_body(
                amount=amt,
                address=addr,
                network_id=nid,
                tag=clean_tag,
                no_tag=clean_tag is None,
            )
            return as_dict(
                await client.post_json(
                    client.exchange_path(f"{_FUNDS}/withdraws/currency/{cid}"),
                    private=True,
                    json=body,
                )
            )

        return await run_with_client(instance, _call, require_withdrawals=True)

    @mcp.tool()
    async def ramzinex_confirm_withdraw(
        withdraw_id: int,
        code: str,
        ga_code: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Confirm a pending withdrawal with 2FA codes — WARNING: moves REAL funds.

        Persian purpose: تأیید برداشت با کدهای امنیتی (انتقال وجه واقعی).
        Requires configured credentials AND ``enable_withdrawals=true`` (and
        ``read_only=false``); otherwise it returns
        ``{"error": "withdrawals_disabled", ...}`` without contacting the API.
        Maps to ``POST
        /exchange/api/{ver}/exchange/users/me/funds/withdraws/{withdraw_id}/verify``
        with body ``{code, ga_code}``. This finalizes an irreversible
        withdrawal.

        Args:
            withdraw_id: Numeric id of the withdrawal to confirm (from
                ``ramzinex_submit_withdraw``).
            code: SMS/email verification code (non-empty).
            ga_code: Google Authenticator (TOTP) code (non-empty).
            instance: Configured instance to use (default when omitted).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            wid = validate_id(withdraw_id, field="withdraw_id")
            c = validate_non_empty_string(code, field="code")
            ga = validate_non_empty_string(ga_code, field="ga_code")
            body = build_body(code=c, ga_code=ga)
            return as_dict(
                await client.post_json(
                    client.exchange_path(f"{_FUNDS}/withdraws/{wid}/verify"),
                    private=True,
                    json=body,
                )
            )

        return await run_with_client(instance, _call, require_withdrawals=True)
