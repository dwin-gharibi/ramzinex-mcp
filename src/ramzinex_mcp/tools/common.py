from __future__ import annotations
from typing import Any

from mcp.server.fastmcp import FastMCP

from ..client import RamzinexClient
from ..config import get_settings
from ._base import run_with_client


def register(mcp: FastMCP) -> None:
    """Register the common tools on ``mcp``."""

    @mcp.tool()
    async def ramzinex_authenticate(instance: str | None = None) -> dict[str, Any]:
        """Authenticate an instance and cache its bearer token (no token leaked).

        Persian purpose: احراز هویت و دریافت توکن. Runs the api_key + secret
        ``getToken`` login flow (``POST
        /exchange/api/{ver}/exchange/auth/api_key/getToken``) and caches the
        resulting bearer token in memory for subsequent private calls. If the
        instance is configured with a pre-issued ``api_token`` instead, it simply
        reports success. The token value is NEVER returned.

        Args:
            instance: Configured instance to authenticate (default when omitted).

        Returns:
            ``{authenticated: true, instance, method}`` on success, where
            ``method`` is ``"api_token"`` or ``"api_key"``; otherwise a
            structured error.
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            ok = await client.authenticate()
            return {
                "authenticated": bool(ok),
                "instance": instance or get_settings().default_instance,
                "method": client.auth_method,
            }

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def healthcheck(instance: str | None = None) -> dict[str, Any]:
        """Check that Ramzinex is reachable via a lightweight public endpoint.

        Persian purpose: بررسی در دسترس بودن رمزینکس. Calls the public
        ``GET /exchange/api/{ver}/exchange/pairs`` endpoint (no auth) and reports
        whether the API responded. Returns ``{reachable, pairs_count?}`` on
        success or a structured error otherwise.

        Args:
            instance: Name of the configured Ramzinex instance. Defaults to the
                configured default instance when omitted (the public bases work
                without any token).
        """

        async def _call(client: RamzinexClient) -> dict[str, Any]:
            data = await client.get_json(client.exchange_path("pairs"), private=False)
            count: int | None = None
            if isinstance(data, dict):
                payload = data.get("data")
                if isinstance(payload, list):
                    count = len(payload)
                elif isinstance(payload, dict) and isinstance(
                    payload.get("pairs"), list
                ):
                    count = len(payload["pairs"])
            result: dict[str, Any] = {"reachable": True}
            if count is not None:
                result["pairs_count"] = count
            return result

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def list_instances() -> dict[str, Any]:
        """List the configured Ramzinex instances (no secrets).

        Persian purpose: فهرست نمونه‌های پیکربندی‌شده. Useful for discovering
        which ``instance`` values the other tools accept and which ones are set
        up for trading, withdrawals, or account control. Credential values
        (api_token, api_key, secret) are NEVER returned — only booleans saying
        whether they are configured.

        Returns:
            ``{default_instance, instances: [{name, public_base_url,
            private_base_url, api_version, auth_header_name, has_credentials,
            auth_method, enable_trading, enable_withdrawals, account_control,
            read_only, trading_allowed, withdrawals_allowed,
            account_control_allowed, send_x_api_key, verify_ssl}]}``.
        """
        settings = get_settings()
        instances = []
        for name, cfg in sorted(settings.instances.items()):
            if cfg.api_token:
                auth_method = "api_token"
            elif cfg.api_key and cfg.secret:
                auth_method = "api_key"
            else:
                auth_method = "none"
            instances.append(
                {
                    "name": name,
                    "public_base_url": cfg.public_base_url,
                    "private_base_url": cfg.private_base_url,
                    "api_version": cfg.api_version,
                    "auth_header_name": cfg.auth_header_name,
                    "has_credentials": cfg.has_credentials,
                    "auth_method": auth_method,
                    "enable_trading": cfg.enable_trading,
                    "enable_withdrawals": cfg.enable_withdrawals,
                    "account_control": cfg.account_control,
                    "read_only": cfg.read_only,
                    "trading_allowed": cfg.trading_allowed(),
                    "withdrawals_allowed": cfg.withdrawals_allowed(),
                    "account_control_allowed": cfg.account_control_allowed(),
                    "send_x_api_key": cfg.send_x_api_key,
                    "verify_ssl": cfg.verify_ssl,
                }
            )
        return {
            "default_instance": settings.default_instance,
            "instances": instances,
        }
