from __future__ import annotations
from typing import Any
from mcp.server.fastmcp import FastMCP

from .. import catalog


def register(mcp: FastMCP) -> None:
    """Register the docs tool on ``mcp``."""

    @mcp.tool()
    async def ramzinex_docs(topic: str | None = None) -> dict[str, Any]:
        """Return offline documentation about Ramzinex and this server's tools.

        Persian purpose: راهنمای رمزینکس و ابزارها. Use this to learn what
        Ramzinex offers and how each tool maps to the underlying API, without
        making any network call. Links point to
        https://ramzinex.com/exchange/apidocs.

        Args:
            topic: Optional tool name (e.g. ``ramzinex_get_pairs``) to fetch docs
                for a single tool. When omitted, returns the service overview
                plus the full tool list.

        Returns:
            A dict with service metadata and matching tool documentation.
        """
        if topic:
            tool = catalog.tool_by_name(topic)
            if tool is None:
                known = ", ".join(t["name"] for t in catalog.TOOLS)
                return {
                    "error": f"Unknown topic '{topic}'. Known tools: {known}.",
                    "error_type": "validation_error",
                }
            return {
                "service": catalog.SERVICE["name"],
                "docs_url": catalog.DOCS_BASE_URL,
                "tool": tool,
            }

        return {
            "service": catalog.SERVICE,
            "docs_url": catalog.DOCS_BASE_URL,
            "tools": catalog.TOOLS,
        }
