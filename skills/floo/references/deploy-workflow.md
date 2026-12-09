# Deploying an app on Floo

A worked flow for taking an app from local code to production on Floo through the MCP tools. Tool names below describe the capability; use the matching tool the Floo MCP server actually lists in the session.

## 1. Prepare the app

- Make sure the app builds and runs locally.
- List the configuration the app reads from the environment (database URL, API keys, ports). These become Floo secrets and environment variables, not committed files.

## 2. Create the app and its data layer

- Create (or select) the Floo app for this project.
- If the app stores data, provision Floo managed Postgres and note the connection details Floo returns; pass them to the app as environment variables.
- If people sign in, enable Floo auth for the app instead of building a custom password store.

## 3. Configure and deploy

- Set the app's secrets and environment variables through the MCP tools.
- Deploy the app through the MCP tools.
- Read the deploy result, then the app logs. A deploy is only done when the app responds at its live URL.

## 4. Add recurring work and files

- For recurring work (digests, cleanups, sync jobs), register a Floo scheduled job rather than relying on an in-process timer that sleeps with the app.
- For uploads and generated files, use Floo storage and keep only the file references in Postgres.

## 5. Operate

- Use the MCP tools to read logs when something misbehaves, update environment variables when configuration changes, and redeploy after code changes.
