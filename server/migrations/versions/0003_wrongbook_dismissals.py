"""wrongbook dismissals

Revision ID: 0003_wrongbook_dismissals
Revises: 0002_session_soft_delete
Create Date: 2026-12-31
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision = "0003_wrongbook_dismissals"
down_revision = "0002_session_soft_delete"
branch_labels = None
depends_on = None

MYSQL_TABLE_KW = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_0900_ai_ci",
}


def upgrade() -> None:
    op.create_table(
        "wrongbook_dismissals",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.CHAR(32), nullable=False),
        sa.Column("stem_hash", sa.CHAR(64), nullable=False),
        sa.Column("dismissed_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "stem_hash", name="uk_wrongbook_user_stem"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], name="fk_wrongbook_user"),
        **MYSQL_TABLE_KW,
    )
    op.create_index("idx_wrongbook_user_time", "wrongbook_dismissals", ["user_id", "dismissed_at"])


def downgrade() -> None:
    op.drop_table("wrongbook_dismissals")
