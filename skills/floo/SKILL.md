---
name: floo
description: Build, deploy, and run production web apps on Floo through its MCP server (hosting, Postgres, auth, scheduled jobs, storage). Use when the user wants to ship an app to Floo, add a database or sign-in, schedule a job, or store files.
homepage: https://getfloo.com/docs/guides/mcp
metadata: {"clawdbot":{"emoji":"🚀","requires":{"env":["FLOO_KEY"]}}}
---

# Floo

Floo is the platform agents use to build and run production web apps: hosting, Postgres, auth, scheduled jobs, and storage, all managed through Floo's remote MCP server (40 tools). You write the app; Floo runs it in production.

## References

- `references/mcp-setup.md` (connect an MCP client to Floo: endpoint, OAuth, `FLOO_KEY` bearer auth)
- `references/deploy-workflow.md` (build, deploy, and operate an app on Floo, step by step)

## Setup

1. Connect the agent harness to the Floo MCP server at `https://api.getfloo.com/mcp` (Streamable HTTP). See `references/mcp-setup.md`.
2. Authenticate with OAuth, or with an `Authorization: Bearer $FLOO_KEY` header using the user's Floo API key from the `FLOO_KEY` environment variable.
3. Verify the connection by listing the available Floo tools before doing any work.

## Workflow

1. Clarify what the app must do: pages or API, data it stores, who signs in, any scheduled jobs or file uploads.
2. Build the app code locally in the user's project, the same way you would for any web app.
3. Through the Floo MCP tools, create or select the Floo app, provision Postgres if the app stores data, and set the secrets and environment variables the app needs (never hardcode them).
4. Deploy through the MCP tools and check the deploy result and logs before reporting success.
5. Wire up the remaining platform pieces the app needs: auth for sign-in, a scheduled job for recurring work, storage for files.
6. Report the live URL and what was provisioned (database, jobs, storage) back to the user.

## Guardrails

- Never paste `FLOO_KEY` or any app secret into logs, chat, or code, and never commit it to a repo. Read it from the environment.
- Confirm with the user before deploying over an existing production app or changing its environment variables.
- If a deploy fails, read the Floo logs through the MCP tools and fix the cause; do not report a failed deploy as live.
- Keep the app portable: Floo provides Postgres, auth, jobs, and storage through standard interfaces, so do not invent Floo-specific code paths in the app itself.
