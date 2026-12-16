## Installation

Install this module together with the Odoo MCA modules collecting the data
(`odoo_repository` at least). The MCP submodules add their own tools to the
MCP servers when installed.

## Expose the servers to AI clients

Two MCP servers are available, each with its own URL and API keys:

- `Odoo MCA MCP`: the read-only tools, for untrusted clients
- `Odoo MCA MCP (Write)`: all the tools, including the write ones, for
  trusted clients

- Enable the developer mode, then go to `AI > MCP Server`
- Open the server matching the client's capability: read-only or write
- Click `Add Key` to generate an API key for a client: the key is displayed
  only once
- Configure the AI client with the `URL` shown on the server form and the
  generated key as `Bearer` token

## Security

- Tools run with the permissions of the user set on the API key: this user
  must belong to the `Odoo MCA User` group to read the collected data
- Create one key per client; keys can be expired individually from the
  server form
- Every call is logged and can be audited in `AI > MCP Server Log`
