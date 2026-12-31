"""share snapshot summary source

Revision ID: 0004_share_summary_source
Revises: 0003_wrongbook_dismissals
Create Date: 2026-12-31
"""

import sqlalchemy as sa
from alembic import op

revision = "0004_share_summary_source"
down_revision = "0003_wrongbook_dismissals"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("share_snapshots", sa.Column("summary_source", sa.String(16), nullable=True))
    op.execute(
        "UPDATE share_snapshots s JOIN reports r ON s.session_id = r.session_id "
        "SET s.summary_source = r.summary_source"
    )
    op.alter_column("share_snapshots", "summary_source", existing_type=sa.String(16), nullable=False)


def downgrade() -> None:
    op.drop_column("share_snapshots", "summary_source")
