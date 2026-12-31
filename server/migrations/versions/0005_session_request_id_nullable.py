"""nullable request id for soft-deleted sessions

Revision ID: 0005_session_request_id_nullable
Revises: 0004_share_summary_source
Create Date: 2026-12-31
"""

import sqlalchemy as sa
from alembic import op

revision = "0005_session_request_id_nullable"
down_revision = "0004_share_summary_source"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "sessions",
        "request_id",
        existing_type=sa.String(64),
        nullable=True,
    )
    op.execute("UPDATE sessions SET request_id = NULL WHERE deleted_at IS NOT NULL")


def downgrade() -> None:
    op.execute("UPDATE sessions SET request_id = CONCAT('del-', session_id) WHERE request_id IS NULL")
    op.alter_column(
        "sessions",
        "request_id",
        existing_type=sa.String(64),
        nullable=False,
    )
