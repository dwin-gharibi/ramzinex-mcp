from __future__ import annotations
import logging

from mcp.server.fastmcp import FastMCP

from . import prompts
from .config import get_settings
from .tools import access, common, docs, funds, market, orders, rewards, wallet

SERVER_NAME = "ramzinex-mcp"

SERVER_INSTRUCTIONS = (
    "MCP server wrapping the Ramzinex (رمزینکس) cryptocurrency exchange. Public "
    "tools (no auth) cover market pairs, orderbooks, prices, currencies, and "
    "networks; private tools cover orders, funds/balances, deposits, "
    "withdrawals, wallet addresses, rewards/commissions, and API-key access "
    "management. Ramzinex uses two API bases — a public one and a private one — "
    "and this server routes each call to the right base automatically. Private "
    "calls send TWO non-standard headers (NOT 'Authorization'): "
    "'Authorization2: Bearer <token>' and 'x-api-key: <api_key>'. THREE "
    "per-instance safety flags (all default off) gate sensitive actions: "
    "'enable_trading' (place/cancel orders), 'enable_withdrawals' "
    "(submit/confirm withdraw + allocate deposit address), and "
    "'account_control' (edit API-key access); a master 'read_only' forces all "
    "three off. When a gate is off the tool returns a structured refusal "
    "without calling the API. Many named instances = different accounts/keys; "
    "every API tool accepts an optional 'instance'. Call 'list_instances' to "
    "see configured instances (never secrets) and 'ramzinex_docs' for an "
    "overview. This is an unofficial, community-built integration."
)


def build_server() -> FastMCP:
    """Build and return a configured :class:`FastMCP` server.

    Registers every tool module plus the prompts and applies the configured log
    level. This is the single entry point used by the CLI, tests, and the smoke
    test.
    """
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO)
    )

    mcp = FastMCP(name=SERVER_NAME, instructions=SERVER_INSTRUCTIONS)

    market.register(mcp)
    orders.register(mcp)
    funds.register(mcp)
    wallet.register(mcp)
    rewards.register(mcp)
    access.register(mcp)
    common.register(mcp)
    docs.register(mcp)

    prompts.register(mcp)

    return mcp


mcp = build_server()
