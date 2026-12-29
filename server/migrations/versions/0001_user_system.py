"""user system initial schema (MySQL 8)

Revision ID: 0001_user_system
Revises:
Create Date: 2026-12-29
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision = "0001_user_system"
down_revision = None
branch_labels = None
depends_on = None

MYSQL_TABLE_KW = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_0900_ai_ci",
}


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.CHAR(32), nullable=False),
        sa.Column("openid", sa.String(64), nullable=False),
        sa.Column("nickname", sa.String(64), nullable=False, server_default="微信用户"),
        sa.Column("avatar_url", sa.String(512), nullable=False, server_default=""),
        sa.Column("created_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.Column("last_login_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", name="uk_users_user_id"),
        sa.UniqueConstraint("openid", name="uk_users_openid"),
        **MYSQL_TABLE_KW,
    )

    op.create_table(
        "sessions",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("session_id", sa.CHAR(32), nullable=False),
        sa.Column("user_id", sa.CHAR(32), nullable=False),
        sa.Column("request_id", sa.String(64), nullable=False),
        sa.Column("topic", sa.String(500), nullable=False),
        sa.Column("difficulty", sa.String(16), nullable=False),
        sa.Column("requested_count", sa.SmallInteger(), nullable=False),
        sa.Column("actual_count", sa.SmallInteger(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("source_type", sa.String(16), nullable=False, server_default="topic"),
        sa.Column("source_knowledge_points", sa.JSON(), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("model", sa.String(64), nullable=False, server_default=""),
        sa.Column("prompt_version", sa.String(32), nullable=False, server_default=""),
        sa.Column("prompt_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("completion_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failure_stage", sa.String(32), nullable=True),
        sa.Column("failure_code", sa.String(32), nullable=True),
        sa.Column("failure_message", sa.String(500), nullable=True),
        sa.Column("created_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.Column("updated_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.Column("completed_at", mysql.DATETIME(fsp=6), nullable=True),
        sa.Column("report_generated_at", mysql.DATETIME(fsp=6), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("session_id", name="uk_sessions_session_id"),
        sa.UniqueConstraint("user_id", "request_id", name="uk_sessions_user_request"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], name="fk_sessions_user"),
        **MYSQL_TABLE_KW,
    )
    op.create_index("idx_sessions_user_created", "sessions", ["user_id", "created_at"])
    op.create_index("idx_sessions_user_status_created", "sessions", ["user_id", "status", "created_at"])
    op.create_index("idx_sessions_user_reported", "sessions", ["user_id", "report_generated_at"])

    op.create_table(
        "questions",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("session_id", sa.CHAR(32), nullable=False),
        sa.Column("question_id", sa.String(16), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("type", sa.String(8), nullable=False),
        sa.Column("stem", sa.String(1000), nullable=False),
        sa.Column("options", sa.JSON(), nullable=False),
        sa.Column("answer_key", sa.CHAR(1), nullable=False),
        sa.Column("explanation", sa.String(1000), nullable=False),
        sa.Column("knowledge_point", sa.String(64), nullable=False),
        sa.Column("source", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("session_id", "question_id", name="uk_questions_session_q"),
        sa.ForeignKeyConstraint(["session_id"], ["sessions.session_id"], name="fk_questions_session", ondelete="CASCADE"),
        **MYSQL_TABLE_KW,
    )
    op.create_index("idx_questions_session_seq", "questions", ["session_id", "seq"])
    op.create_index("idx_questions_kp", "questions", ["knowledge_point"])

    op.create_table(
        "answers",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("session_id", sa.CHAR(32), nullable=False),
        sa.Column("question_id", sa.String(16), nullable=False),
        sa.Column("selected_key", sa.CHAR(1), nullable=False),
        sa.Column("elapsed_ms", sa.Integer(), nullable=False),
        sa.Column("correct", sa.Boolean(), nullable=False),
        sa.Column("answered_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("session_id", "question_id", name="uk_answers_session_q"),
        sa.ForeignKeyConstraint(["session_id"], ["sessions.session_id"], name="fk_answers_session", ondelete="CASCADE"),
        **MYSQL_TABLE_KW,
    )
    op.create_index("idx_answers_session_correct", "answers", ["session_id", "correct"])

    op.create_table(
        "reports",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("session_id", sa.CHAR(32), nullable=False),
        sa.Column("summary", sa.JSON(), nullable=False),
        sa.Column("summary_source", sa.String(16), nullable=False),
        sa.Column("weak_points", sa.JSON(), nullable=False),
        sa.Column("correct_count", sa.SmallInteger(), nullable=False),
        sa.Column("score_pct", sa.SmallInteger(), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=False),
        sa.Column("generated_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.Column("prompt_version", sa.String(32), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("session_id", name="uk_reports_session"),
        sa.ForeignKeyConstraint(["session_id"], ["sessions.session_id"], name="fk_reports_session", ondelete="CASCADE"),
        **MYSQL_TABLE_KW,
    )

    op.create_table(
        "share_snapshots",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("share_id", sa.CHAR(32), nullable=False),
        sa.Column("session_id", sa.CHAR(32), nullable=False),
        sa.Column("user_id", sa.CHAR(32), nullable=False),
        sa.Column("nickname", sa.String(64), nullable=False),
        sa.Column("topic", sa.String(500), nullable=False),
        sa.Column("difficulty", sa.String(16), nullable=False),
        sa.Column("total", sa.SmallInteger(), nullable=False),
        sa.Column("correct_count", sa.SmallInteger(), nullable=False),
        sa.Column("score_pct", sa.SmallInteger(), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=False),
        sa.Column("summary", sa.JSON(), nullable=False),
        sa.Column("finished_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.Column("created_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("share_id", name="uk_share_share_id"),
        sa.UniqueConstraint("session_id", name="uk_share_session"),
        sa.ForeignKeyConstraint(["session_id"], ["sessions.session_id"], name="fk_share_session", ondelete="CASCADE"),
        **MYSQL_TABLE_KW,
    )

    op.create_table(
        "ai_call_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("session_id", sa.CHAR(32), nullable=False),
        sa.Column("user_id", sa.CHAR(32), nullable=True),
        sa.Column("owner_openid_tail", sa.String(8), nullable=False, server_default=""),
        sa.Column("purpose", sa.String(16), nullable=False),
        sa.Column("attempt", sa.SmallInteger(), nullable=False),
        sa.Column("model", sa.String(64), nullable=False),
        sa.Column("prompt_version", sa.String(32), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("prompt_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("completion_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("outcome", sa.String(32), nullable=False),
        sa.Column("error_code", sa.String(32), nullable=True),
        sa.Column("created_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        **MYSQL_TABLE_KW,
    )
    op.create_index("idx_ai_logs_session", "ai_call_logs", ["session_id"])
    op.create_index("idx_ai_logs_created", "ai_call_logs", ["created_at"])


def downgrade() -> None:
    op.drop_table("ai_call_logs")
    op.drop_table("share_snapshots")
    op.drop_table("reports")
    op.drop_table("answers")
    op.drop_table("questions")
    op.drop_table("sessions")
    op.drop_table("users")
