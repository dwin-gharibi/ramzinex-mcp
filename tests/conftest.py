"""Shared pytest fixtures for ramzinex-mcp tests.

Tests run fully offline: all HTTP traffic to Ramzinex is mocked with ``respx``
and no real token is required.

Tests must never depend on ambient ``RAMZINEX*`` environment variables, so the
``clean_env`` fixture (autouse) strips them and clears the cached settings before
and after every test. Helpers let individual tests configure exactly the
instances they need.
"""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
import respx

from ramzinex_mcp import config

_RAMZINEX_PREFIXES = ("RAMZINEX__", "RAMZINEX_")
TEST_PUBLIC_BASE = "https://publicapi.ramzinex.test"
TEST_PRIVATE_BASE = "https://private.ramzinex.test"
TEST_TOKEN = "TESTTOKEN"


def _strip_ramzinex_env() -> None:
    for key in list(os.environ):
        if key.startswith(_RAMZINEX_PREFIXES):
            del os.environ[key]


@pytest.fixture(autouse=True)
def clean_env(request: pytest.FixtureRequest) -> Iterator[None]:
    """Remove RAMZINEX* env vars and reset cached settings around each test.

    Live tests (under ``tests/live/``) need the real token supplied in the
    environment, so they are exempt from the env-stripping — only the settings
    cache is reset for them.
    """
    is_live = "live" in request.path.parts
    if not is_live:
        _strip_ramzinex_env()
    config.get_settings.cache_clear()
    yield
    config.get_settings.cache_clear()


@pytest.fixture
def set_instance(monkeypatch: pytest.MonkeyPatch):
    """Return a helper to configure a named instance via nested env vars."""

    def _set(
        name: str,
        *,
        api_token: str | None = None,
        api_key: str | None = None,
        secret: str | None = None,
        public_base_url: str = TEST_PUBLIC_BASE,
        private_base_url: str = TEST_PRIVATE_BASE,
        auth_header_name: str | None = None,
        enable_trading: bool | None = None,
        enable_withdrawals: bool | None = None,
        account_control: bool | None = None,
        read_only: bool | None = None,
        send_x_api_key: bool | None = None,
        default: bool = False,
    ) -> None:
        upper = name.upper()
        monkeypatch.setenv(
            f"RAMZINEX__INSTANCES__{upper}__PUBLIC_BASE_URL", public_base_url
        )
        monkeypatch.setenv(
            f"RAMZINEX__INSTANCES__{upper}__PRIVATE_BASE_URL", private_base_url
        )
        if api_token is not None:
            monkeypatch.setenv(
                f"RAMZINEX__INSTANCES__{upper}__API_TOKEN", api_token
            )
        if api_key is not None:
            monkeypatch.setenv(f"RAMZINEX__INSTANCES__{upper}__API_KEY", api_key)
        if secret is not None:
            monkeypatch.setenv(f"RAMZINEX__INSTANCES__{upper}__SECRET", secret)
        if auth_header_name is not None:
            monkeypatch.setenv(
                f"RAMZINEX__INSTANCES__{upper}__AUTH_HEADER_NAME", auth_header_name
            )

        def _flag(field: str, value: bool | None) -> None:
            if value is not None:
                monkeypatch.setenv(
                    f"RAMZINEX__INSTANCES__{upper}__{field}",
                    "true" if value else "false",
                )

        _flag("ENABLE_TRADING", enable_trading)
        _flag("ENABLE_WITHDRAWALS", enable_withdrawals)
        _flag("ACCOUNT_CONTROL", account_control)
        _flag("READ_ONLY", read_only)
        _flag("SEND_X_API_KEY", send_x_api_key)
        if default:
            monkeypatch.setenv("RAMZINEX__DEFAULT_INSTANCE", name)
        config.get_settings.cache_clear()

    return _set


@pytest.fixture
def default_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Configure a single ``default`` instance with a token (shorthand form)."""
    monkeypatch.setenv("RAMZINEX_PUBLIC_BASE_URL", TEST_PUBLIC_BASE)
    monkeypatch.setenv("RAMZINEX_PRIVATE_BASE_URL", TEST_PRIVATE_BASE)
    monkeypatch.setenv("RAMZINEX_API_TOKEN", TEST_TOKEN)
    config.get_settings.cache_clear()


@pytest.fixture
def respx_mock() -> Iterator[respx.MockRouter]:
    """Provide a ``respx`` router so tests can mock Ramzinex HTTP responses."""
    with respx.mock(assert_all_called=False) as router:
        yield router


@pytest.fixture
def server(default_env: None):
    """Build a FastMCP server bound to the default test instance."""
    from ramzinex_mcp.server import build_server

    return build_server()


def structured(result) -> dict:
    """Extract the structured dict from a FastMCP ``call_tool`` result.

    FastMCP returns a ``(content, structured)`` tuple from ``call_tool`` (newer
    versions) or the structured content directly (older versions).
    """
    if isinstance(result, tuple):
        return result[1]
    return result
