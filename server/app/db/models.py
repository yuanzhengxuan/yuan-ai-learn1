"""app/db/models.py · MySQL ORM 模型（与《用户系统方案设计文档》§4.2 对齐）。

约定：时间列统一存 UTC（naive datetime）；JSON 列使用 MySQL JSON。
"""

from datetime import datetime

from sqlalchemy import (
    CHAR,
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.mysql import DATETIME as MYSQL_DATETIME
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

DT = DateTime().with_variant(MYSQL_DATETIME(fsp=6), "mysql")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(CHAR(32), nullable=False, unique=True)
    openid: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    nickname: Mapped[str] = mapped_column(String(64), nullable=False, default="微信用户")
    avatar_url: Mapped[str] = mapped_column(String(512), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DT, nullable=False)
    last_login_at: Mapped[datetime] = mapped_column(DT, nullable=False)


class SessionModel(Base):
    __tablename__ = "sessions"
    __table_args__ = (
        UniqueConstraint("user_id", "request_id", name="uk_sessions_user_request"),
        Index("idx_sessions_user_created", "user_id", "created_at"),
        Index("idx_sessions_user_status_created", "user_id", "status", "created_at"),
        Index("idx_sessions_user_reported", "user_id", "report_generated_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(CHAR(32), nullable=False, unique=True)
    user_id: Mapped[str] = mapped_column(CHAR(32), nullable=False)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    topic: Mapped[str] = mapped_column(String(500), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(16), nullable=False)
    requested_count: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    actual_count: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    source_type: Mapped[str] = mapped_column(String(16), nullable=False, default="topic")
    source_knowledge_points: Mapped[list | None] = mapped_column(JSON, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    model: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    prompt_version: Mapped[str] = mapped_column(String(32), nullable=False, default="")
    prompt_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failure_stage: Mapped[str | None] = mapped_column(String(32), nullable=True)
    failure_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    failure_message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DT, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DT, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DT, nullable=True)
    report_generated_at: Mapped[datetime | None] = mapped_column(DT, nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DT, nullable=True)


class QuestionModel(Base):
    __tablename__ = "questions"
    __table_args__ = (
        UniqueConstraint("session_id", "question_id", name="uk_questions_session_q"),
        Index("idx_questions_session_seq", "session_id", "seq"),
        Index("idx_questions_kp", "knowledge_point"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(CHAR(32), nullable=False)
    question_id: Mapped[str] = mapped_column(String(16), nullable=False)
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    type: Mapped[str] = mapped_column(String(8), nullable=False)
    stem: Mapped[str] = mapped_column(String(1000), nullable=False)
    options: Mapped[list] = mapped_column(JSON, nullable=False)
    answer_key: Mapped[str] = mapped_column(CHAR(1), nullable=False)
    explanation: Mapped[str] = mapped_column(String(1000), nullable=False)
    knowledge_point: Mapped[str] = mapped_column(String(64), nullable=False)
    source: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class AnswerModel(Base):
    __tablename__ = "answers"
    __table_args__ = (
        UniqueConstraint("session_id", "question_id", name="uk_answers_session_q"),
        Index("idx_answers_session_correct", "session_id", "correct"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(CHAR(32), nullable=False)
    question_id: Mapped[str] = mapped_column(String(16), nullable=False)
    selected_key: Mapped[str] = mapped_column(CHAR(1), nullable=False)
    elapsed_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    answered_at: Mapped[datetime] = mapped_column(DT, nullable=False)


class ReportModel(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(CHAR(32), nullable=False, unique=True)
    summary: Mapped[list] = mapped_column(JSON, nullable=False)
    summary_source: Mapped[str] = mapped_column(String(16), nullable=False)
    weak_points: Mapped[list] = mapped_column(JSON, nullable=False)
    correct_count: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    score_pct: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DT, nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(32), nullable=False)


class ShareSnapshotModel(Base):
    __tablename__ = "share_snapshots"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    share_id: Mapped[str] = mapped_column(CHAR(32), nullable=False, unique=True)
    session_id: Mapped[str] = mapped_column(CHAR(32), nullable=False, unique=True)
    user_id: Mapped[str] = mapped_column(CHAR(32), nullable=False)
    nickname: Mapped[str] = mapped_column(String(64), nullable=False)
    topic: Mapped[str] = mapped_column(String(500), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(16), nullable=False)
    total: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    correct_count: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    score_pct: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    summary: Mapped[list] = mapped_column(JSON, nullable=False)
    summary_source: Mapped[str] = mapped_column(String(16), nullable=False)
    finished_at: Mapped[datetime] = mapped_column(DT, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DT, nullable=False)


class AiCallLogModel(Base):
    __tablename__ = "ai_call_logs"
    __table_args__ = (
        Index("idx_ai_logs_session", "session_id"),
        Index("idx_ai_logs_created", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(CHAR(32), nullable=False)
    user_id: Mapped[str | None] = mapped_column(CHAR(32), nullable=True)
    owner_openid_tail: Mapped[str] = mapped_column(String(8), nullable=False, default="")
    purpose: Mapped[str] = mapped_column(String(16), nullable=False)
    attempt: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    model: Mapped[str] = mapped_column(String(64), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(32), nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    prompt_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DT, nullable=False)


class WrongbookDismissalModel(Base):
    __tablename__ = "wrongbook_dismissals"
    __table_args__ = (
        UniqueConstraint("user_id", "stem_hash", name="uk_wrongbook_user_stem"),
        Index("idx_wrongbook_user_time", "user_id", "dismissed_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(CHAR(32), nullable=False)
    stem_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    dismissed_at: Mapped[datetime] = mapped_column(DT, nullable=False)
