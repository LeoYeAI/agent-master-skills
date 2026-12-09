# Floo MCP setup

Floo exposes a remote MCP server. There is nothing to install locally: any MCP client that supports Streamable HTTP can connect.

- Endpoint: `https://api.getfloo.com/mcp`
- Transport: Streamable HTTP
- Auth: OAuth, or an `Authorization: Bearer <key>` header with the user's Floo API key
- Docs: https://getfloo.com/docs/guides/mcp

## API key

The user creates a Floo API key in their Floo account and exposes it to the agent as an environment variable:

```bash
export FLOO_KEY="..."   # the user's Floo API key; never commit this value
```

## Generic MCP client config

Most harnesses accept a JSON server entry like this (exact key names vary by client; the URL and header are the parts that matter):

```json
{
  "mcpServers": {
    "floo": {
      "type": "streamable-http",
      "url": "https://api.getfloo.com/mcp",
      "headers": {
        "Authorization": "Bearer ${FLOO_KEY}"
      }
    }
  }
}
```

## OAuth

Clients that support OAuth for remote MCP servers can omit the header and sign in interactively against the same endpoint instead. Use OAuth when the user prefers not to handle an API key; use the bearer header for headless or scripted setups.

## Verify

After configuring, restart or reload the client and confirm the Floo tools (40 tools covering apps, deploys, Postgres, auth, scheduled jobs, storage, secrets, and logs) are listed before starting work.
