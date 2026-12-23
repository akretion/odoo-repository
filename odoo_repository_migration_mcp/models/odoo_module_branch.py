# Copyright 2026  Akretion (https://www.akretion.com).
# @author Sébastien Alix <sebastien.alix@akretion.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl)

from typing import Literal

import pydantic

from odoo import models

from odoo.addons.odoo_repository_mcp.utils import NullableStr, mcp_tool

MigrationState = Literal[
    "fully_ported",
    "migrate",
    "port_commits",
    "review_migration",
    "replaced",
    "moved_to_standard",
    "moved_to_oca",
    "moved_to_generic",
]


class MigrationStatus(pydantic.BaseModel):
    """Migration status of a module for a migration path."""

    source_version: str = pydantic.Field(description="Source Odoo version.")
    target_version: str = pydantic.Field(description="Target Odoo version.")
    status: MigrationState = pydantic.Field(
        description=(
            "Migration status: fully_ported, migrate, port_commits, "
            "review_migration, replaced, moved_to_standard, moved_to_oca "
            "or moved_to_generic."
        )
    )
    renamed_to: NullableStr = None
    replaced_by: NullableStr = None
    last_source_scanned_commit: NullableStr = None
    last_target_scanned_commit: NullableStr = None
    pr_url: NullableStr = None


class MigrationStatusInput(pydantic.BaseModel):
    """Inputs of the `migration_get_module_status` tool."""

    module: str = pydantic.Field(description="Module technical name.")
    source_version: str | None = pydantic.Field(
        default=None,
        description=(
            "Filter by source Odoo version (e.g. '17.0'). "
            "All the known migration paths otherwise."
        ),
    )
    target_version: str | None = pydantic.Field(
        default=None, description="Filter by target Odoo version (e.g. '18.0')."
    )
    repository: str | None = pydantic.Field(
        default=None, description="Filter by repository ('name' or 'org/name')."
    )


class MigrationStatusOutput(pydantic.BaseModel):
    """Output of the `migration_get_module_status` tool."""

    error: str | None = None
    migrations: list[MigrationStatus]


class MigrationData(pydantic.BaseModel):
    """Migration scan data of a module for a migration path."""

    source_version: str
    target_version: str
    process: NullableStr = None
    results: dict | None = None
    last_source_scanned_commit: NullableStr = None
    last_target_scanned_commit: NullableStr = None
    state: MigrationState
    pr_url: NullableStr = None


class MigrationDataInput(pydantic.BaseModel):
    """Inputs of the `migration_get_data` tool."""

    module: str = pydantic.Field(description="Module technical name.")
    source_version: str = pydantic.Field(
        description="Source Odoo version (e.g. '17.0')."
    )
    target_version: str = pydantic.Field(
        description="Target Odoo version (e.g. '18.0')."
    )
    repository: str | None = pydantic.Field(
        default=None,
        description=(
            "Restrict to one repository ('name' or 'org/name'). "
            "Required when several repositories host the module."
        ),
    )


class MigrationDataOutput(pydantic.BaseModel):
    """Output of the `migration_get_data` tool."""

    error: str | None = None
    migration: MigrationData


class OdooModuleBranch(models.Model):
    _inherit = "odoo.module.branch"

    @mcp_tool(MigrationStatusInput, MigrationStatusOutput)
    def _ai_migration_get_module_status(
        self, module=None, source_version=None, target_version=None, repository=None
    ):
        """Get the migration status of a module for the known migration
        paths.

        The status is read from the migration scan data. When the module
        has no scan data, its confirmed module timelines are returned as
        fallback entries: one entry per timeline, with the timeline
        starting version as target version, a status of 'replaced' or
        'migrate', and no scan commits.
        """
        module_ = self._mcp_get_module(module)
        domain = [("module_branch_id.module_id", "=", module_.id)]
        if source_version:
            domain.append(
                ("source_branch_id", "=", self._mcp_get_branch(source_version).id)
            )
        if target_version:
            domain.append(
                ("target_branch_id", "=", self._mcp_get_branch(target_version).id)
            )
        if repository:
            domain.append(
                ("repository_id", "=", self._mcp_get_repository(repository).id)
            )
        migrations = self.env["odoo.module.branch.migration"].search(domain)
        if not migrations:
            return {
                "migrations": self._mcp_get_status_from_timelines(
                    module_, source_version, target_version, repository
                )
            }
        return {
            "migrations": [
                {
                    "source_version": migration.source_branch_id.name,
                    "target_version": migration.target_branch_id.name,
                    "status": migration.state,
                    "renamed_to": migration.renamed_to_module_id.name,
                    "replaced_by": migration.replaced_by_module_id.name,
                    "last_source_scanned_commit": (
                        migration.last_source_scanned_commit
                    ),
                    "last_target_scanned_commit": (
                        migration.last_target_scanned_commit
                    ),
                    "pr_url": migration.pr_url,
                }
                for migration in migrations
            ]
        }

    def _mcp_get_status_from_timelines(
        self, module, source_version=None, target_version=None, repository=None
    ):
        """Return migration status entries derived from confirmed timelines.

        Fallback of `migration_get_module_status` when the module has no
        migration scan data. Each confirmed timeline produces one entry
        whose target version is the timeline starting version; timelines
        without a starting version (module branch at the last known
        version) are skipped. The status is 'replaced' for a replacement,
        'migrate' otherwise, and no scan commits or PR URL are reported.
        """
        domain = [
            ("module_branch_id.module_id", "=", module.id),
            ("state", "=", "confirmed"),
            ("active", "=", True),
            ("odoo_version_id", "!=", False),
        ]
        if source_version:
            domain.append(
                (
                    "module_branch_id.branch_id",
                    "=",
                    self._mcp_get_branch(source_version).id,
                )
            )
        if target_version:
            domain.append(
                ("odoo_version_id", "=", self._mcp_get_branch(target_version).id)
            )
        if repository:
            domain.append(
                ("repository_id", "=", self._mcp_get_repository(repository).id)
            )
        timelines = self.env["odoo.module.branch.timeline"].search(domain)
        return [
            {
                "source_version": timeline.module_branch_id.branch_id.name,
                "target_version": timeline.odoo_version_id.name,
                "status": (
                    "replaced" if timeline.timeline_type == "replaced" else "migrate"
                ),
                "renamed_to": (
                    timeline.next_module_id.name
                    if timeline.timeline_type == "renamed"
                    else None
                ),
                "replaced_by": (
                    timeline.next_module_id.name
                    if timeline.timeline_type == "replaced"
                    else None
                ),
                "last_source_scanned_commit": None,
                "last_target_scanned_commit": None,
                "pr_url": None,
            }
            for timeline in timelines
        ]

    @mcp_tool(MigrationDataInput, MigrationDataOutput)
    def _ai_migration_get_data(
        self, module=None, source_version=None, target_version=None, repository=None
    ):
        """Get the migration scan data of a module for a migration path."""
        module_ = self._mcp_get_module(module)
        domain = [
            ("module_branch_id.module_id", "=", module_.id),
            ("source_branch_id", "=", self._mcp_get_branch(source_version).id),
            ("target_branch_id", "=", self._mcp_get_branch(target_version).id),
        ]
        if repository:
            domain.append(
                ("repository_id", "=", self._mcp_get_repository(repository).id)
            )
        migrations = self.env["odoo.module.branch.migration"].search(domain)
        if not migrations:
            raise ValueError(
                f"No migration data for module '{module}' from "
                f"'{source_version}' to '{target_version}'."
            )
        if len(migrations) > 1:
            repositories = ", ".join(migrations.mapped("repository_id.display_name"))
            raise ValueError(
                f"Module '{module}' has migration data in several repositories "
                f"from '{source_version}' to '{target_version}': {repositories}. "
                "Please specify the 'repository' input."
            )
        migration = migrations
        data = migration._to_dict()
        data["source_version"] = data.pop("source_branch")
        data["target_version"] = data.pop("target_branch")
        data["state"] = migration.state
        data["pr_url"] = migration.pr_url
        return {"migration": data}
