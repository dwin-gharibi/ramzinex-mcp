from __future__ import annotations

import asyncio
import json

from ramzinex_mcp import catalog
from ramzinex_mcp.server import build_server


async def _run() -> None:
    server = build_server()
    print(f"Server: {server.name}\n")

    print(f"Service: {catalog.SERVICE['name']} ({catalog.SERVICE['persian_name']})")
    print(f"  public base : {catalog.PUBLIC_BASE_URL}")
    print(f"  private base: {catalog.PRIVATE_BASE_URL}")
    print(f"  docs        : {catalog.DOCS_BASE_URL}\n")

    tools = await server.list_tools()
    print(f"{len(tools)} tools registered:\n")
    for tool in sorted(tools, key=lambda t: t.name):
        summary = (tool.description or "").strip().splitlines()
        first_line = summary[0] if summary else "(no description)"
        props = (tool.inputSchema or {}).get("properties", {})
        required = (tool.inputSchema or {}).get("required", [])
        params = ", ".join(sorted(props)) or "(none)"
        print(f"- {tool.name}")
        print(f"    {first_line}")
        print(f"    params: {params}")
        if required:
            print(f"    required: {', '.join(required)}")
        print()

    prompts = await server.list_prompts()
    print(f"{len(prompts)} prompts registered:\n")
    for prompt in sorted(prompts, key=lambda p: p.name):
        print(f"- {prompt.name}: {(prompt.description or '').strip()}")
    print()

    example = next(
        (t for t in tools if t.name == "ramzinex_place_limit_order"), None
    )
    if example is not None:
        print("Full input schema for ramzinex_place_limit_order:")
        print(json.dumps(example.inputSchema, indent=2, ensure_ascii=False))


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()
