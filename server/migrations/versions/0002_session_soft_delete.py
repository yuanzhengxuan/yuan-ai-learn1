"""soft delete mark on sessions

Revision ID: 0002_session_soft_delete
Revises: 0001_user_system
Create Date: 2026-12-31
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision = "0002_session_soft_delete"
down_revision = "0001_user_system"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "sessions",
        sa.Column("deleted_at", mysql.DATETIME(fsp=6), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("sessions", "deleted_at")
