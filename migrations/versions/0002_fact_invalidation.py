"""Durable manual fact cutoffs with redacted audit reasons."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.add_column("audit_events", sa.Column("invalid_at", sa.DateTime(timezone=True)))
    op.add_column("audit_events", sa.Column("reason_redacted", sa.Text()))
    op.create_index(
        "uq_manual_fact",
        "audit_events",
        ["owner_id", "resource_id"],
        unique=True,
        postgresql_where=sa.text("tool_name = 'invalidate_fact'"),
    )


def downgrade() -> None:
    op.drop_index("uq_manual_fact", table_name="audit_events")
    op.drop_column("audit_events", "reason_redacted")
    op.drop_column("audit_events", "invalid_at")
