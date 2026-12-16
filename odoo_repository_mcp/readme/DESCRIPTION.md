Expose the Odoo MCA data through an MCP (Model Context Protocol) server,
for AI agents.

This base module declares the MCP servers and their authentication, and
provides tools to query the collected data:

- the `Odoo MCA MCP` server exposes the read-only tools
- the `Odoo MCA MCP (Write)` server exposes all the tools, including the
  write ones added by the other MCP modules

Both servers have their own URL and API keys: configure read-only clients
with a key on the first one, and trusted clients allowed to create/update
the MCA data with a key on the second one.

This module provides tools to query the collected data:

- search modules, get their details (manifest, dependencies, versions
  history) and explore their dependency graph
- list the known Odoo versions and repositories
