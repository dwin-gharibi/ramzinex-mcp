# Examples

Small, runnable examples for `ramzinex-mcp`. None of these require network
access — they introspect the server locally.

## `inspect_server.py`

Builds the FastMCP server and prints the service metadata, every registered
tool (with a one-line summary and its parameters), the registered prompts, and
the full JSON Schema for `ramzinex_place_limit_order`.

```bash
python examples/inspect_server.py
```

This is handy for confirming what an MCP client will see when it lists tools and
prompts, and for double-checking that each tool exposes the optional `instance`
argument.

## Calling a tool for real

Public market-data tools work with zero configuration:

```bash
python -m ramzinex_mcp            # stdio
# then call ramzinex_get_pairs from your MCP client
```

Private tools need an API token. To trade, also enable trading:

```bash
export RAMZINEX_API_TOKEN=your-secret-token
export RAMZINEX_ENABLE_TRADING=true     # required for place/cancel order tools
python -m ramzinex_mcp
```

Then call, e.g., `ramzinex_get_funds` or `ramzinex_place_limit_order` from your
client. Omit `instance` to use the default, or pass `"instance": "<name>"` to
target a specific configured account (discover names with `list_instances`).
