"""Opt-in live tests against the real Ramzinex API.

These are skipped unless ``RAMZINEX_LIVE=1`` is set. The public tests need no
token; the private tests additionally require ``RAMZINEX_API_TOKEN`` to be set.
They are intentionally read-only — they never place or cancel orders.

Run with::

    RAMZINEX_LIVE=1 pytest tests/live -q
    RAMZINEX_LIVE=1 RAMZINEX_API_TOKEN=... pytest tests/live -q
"""

from __future__ import annotations

import os

import pytest

from ramzinex_mcp.server import build_server

from ..conftest import structured

pytestmark = pytest.mark.skipif(
    os.environ.get("RAMZINEX_LIVE") != "1",
    reason="set RAMZINEX_LIVE=1 to run live tests against the real Ramzinex API",
)

_HAS_TOKEN = bool(os.environ.get("RAMZINEX_API_TOKEN"))


async def _call(name: str, args: dict) -> dict:
    return structured(await build_server().call_tool(name, args))


async def test_live_get_pairs() -> None:
    result = await _call("ramzinex_get_pairs", {})
    assert "error" not in result, result


async def test_live_healthcheck() -> None:
    result = await _call("healthcheck", {})
    assert result.get("reachable") is True, result


async def test_live_get_currencies() -> None:
    result = await _call("ramzinex_get_currencies", {})
    assert "error" not in result, result


@pytest.mark.skipif(not _HAS_TOKEN, reason="requires RAMZINEX_API_TOKEN")
async def test_live_get_funds() -> None:
    result = await _call("ramzinex_get_funds", {})
    assert "error" not in result, result
