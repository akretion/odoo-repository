## Timeline proposals

The write tools (`migration_create_timeline`, `migration_update_timeline`,
`migration_delete_timeline`) create, update and delete timelines, but only
**draft** ones can be updated or deleted: a human reviews and confirms
them in the UI before they impact the migration analysis.

`migration_create_timeline` and `migration_update_timeline` also accept a
`confirm` input to create or confirm a timeline directly: reserve it to
high-confidence proposals, as a confirmed timeline immediately impacts the
migration analysis.

To allow a client to propose timelines:

- configure it with the `Odoo MCA MCP (Write)` server, which exposes the
  write tools (see `odoo_repository_mcp`)
- add its user to the `Migration Timeline Editor` group

Read-only clients only need a key on the `Odoo MCA MCP` server and the
`Odoo MCA User` group (see `odoo_repository_mcp`): the write tools are not
exposed to them at all.
