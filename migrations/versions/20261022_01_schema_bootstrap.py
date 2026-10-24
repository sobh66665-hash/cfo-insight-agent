"""Additive schema bootstrap for the internal-review MVP.

This migration creates missing tables from the reviewed SQLAlchemy metadata.
It does not alter or drop existing legacy tables. Once a stable production
schema is established, future revisions must use frozen, explicit operations
rather than reading live application metadata.
"""
from alembic import op

from app.db import Base
from app import models  # noqa: F401 - register metadata

revision = "20261022_01"
down_revision = None
branch_labels = None
depends_on = None

GOVERNANCE_TABLES = (
    "audit_events",
    "approved_reports",
    "report_reviews",
    "analysis_runs",
    "currency_conversions",
    "financial_records",
    "data_imports",
    "data_deletion_events",
    "data_retention_policies",
    "client_access_grants",
    "companies",
    "workspace_memberships",
    "workspaces",
)


def upgrade() -> None:
    bind = op.get_bind()
    # Also bootstraps an empty development database. Existing tables are left intact.
    Base.metadata.create_all(bind=bind, checkfirst=True)


def downgrade() -> None:
    # Deliberately preserve legacy MVP tables and user/client data.
    bind = op.get_bind()
    for table_name in GOVERNANCE_TABLES:
        table = Base.metadata.tables.get(table_name)
        if table is not None:
            table.drop(bind=bind, checkfirst=True)
