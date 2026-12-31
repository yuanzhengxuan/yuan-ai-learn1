"""storage/mysql_store.py · MySQL 实现（SQLAlchemy 2.x 异步）。

对外协议与 M0 的 SessionStore 一致（以 openid 作为当前用户身份），
内部把 openid 映射到 users.user_id，并完成 Pydantic 模型 ↔ ORM 行转换。
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime

from sqlalchemy import and_, case, delete, func, or_, select, tuple_
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.db.engine import create_sessionmaker
from app.db.models import (
    AiCallLogModel,
    AnswerModel,
    QuestionModel,
    ReportModel,
    SessionModel,
    ShareSnapshotModel,
    User,
    WrongbookDismissalModel,
)
from app.domain.errors import QUOTA_EXCEEDED, RATE_LIMITED, AppError
from app.domain.pagination import decode_cursor, encode_cursor
from app.domain.scoring import score_pct
from app.schemas.session import (
    AiCallLog,
    Answer,
    Failure,
    Option,
    Question,
    Report,
    Session,
    Usage,
    WeakPoint,
)
from app.schemas.user import UserProfile

DEFAULT_NICKNAME = "微信用户"


def _stem_hash(stem: str) -> str:
    return hashlib.sha256((stem or "").strip().encode("utf-8")).hexdigest()


def _naive(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is not None:
        return dt.astimezone(UTC).replace(tzinfo=None)
    return dt


def _aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def _iso_z(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat().replace("+00:00", "Z")


class MySqlStore:
    def __init__(self, engine: AsyncEngine):
        self.engine = engine
        self.sessionmaker = create_sessionmaker(engine)

    # ---------- 用户 ----------
    async def _get_or_create_user(self, db: AsyncSession, openid: str, now_naive: datetime) -> User:
        user = (await db.execute(select(User).where(User.openid == openid))).scalar_one_or_none()
        if user is None:
            user = User(
                user_id=uuid.uuid4().hex,
                openid=openid,
                nickname=DEFAULT_NICKNAME,
                avatar_url="",
                created_at=now_naive,
                last_login_at=now_naive,
            )
            try:
                async with db.begin_nested():
                    db.add(user)
                    await db.flush()
            except IntegrityError:
                user = (await db.execute(select(User).where(User.openid == openid))).scalar_one()
        return user

    async def upsert_user(self, openid: str, *, touch_login: bool = False) -> UserProfile:
        now = _naive(datetime.now(UTC))
        async with self.sessionmaker() as db:
            async with db.begin():
                user = await self._get_or_create_user(db, openid, now)
                if touch_login:
                    user.last_login_at = now
        return UserProfile(userId=user.user_id, nickname=user.nickname, avatarUrl=user.avatar_url)

    async def update_user_profile(
        self,
        openid: str,
        *,
        nickname: str | None = None,
        avatar_url: str | None = None,
    ) -> UserProfile:
        now = _naive(datetime.now(UTC))
        async with self.sessionmaker() as db:
            async with db.begin():
                user = await self._get_or_create_user(db, openid, now)
                if nickname is not None:
                    user.nickname = nickname
                if avatar_url is not None:
                    user.avatar_url = avatar_url
                profile = UserProfile(userId=user.user_id, nickname=user.nickname, avatarUrl=user.avatar_url)
        return profile

    async def delete(self, session_id: str) -> None:
        async with self.sessionmaker() as db:
            async with db.begin():
                row = (
                    await db.execute(select(SessionModel).where(SessionModel.session_id == session_id))
                ).scalar_one_or_none()
                if row is not None:
                    await db.delete(row)

    async def soft_delete_session(self, session_id: str) -> bool:
        now = _naive(datetime.now(UTC))
        async with self.sessionmaker() as db:
            async with db.begin():
                row = (
                    await db.execute(
                        select(SessionModel)
                        .where(
                            SessionModel.session_id == session_id,
                            SessionModel.status == "reported",
                            SessionModel.deleted_at.is_(None),
                        )
                        .with_for_update()
                    )
                ).scalar_one_or_none()
                if row is None:
                    return False
                row.deleted_at = now
                row.updated_at = now
                # MySQL 唯一键允许多个 NULL；释放原 requestId，且不会与用户可控值碰撞。
                row.request_id = None
                return True

    # ---------- 行转换 ----------
    @staticmethod
    def _add_children(db: AsyncSession, session: Session) -> None:
        for q in session.questions:
            db.add(
                QuestionModel(
                    session_id=session.sessionId,
                    question_id=q.id,
                    seq=q.index,
                    type=q.type,
                    stem=q.stem,
                    options=[o.model_dump() for o in q.options],
                    answer_key=q.answerKey,
                    explanation=q.explanation,
                    knowledge_point=q.knowledgePoint,
                    source=q.source,
                )
            )
        for a in session.answers:
            db.add(
                AnswerModel(
                    session_id=session.sessionId,
                    question_id=a.questionId,
                    selected_key=a.selectedKey,
                    elapsed_ms=a.elapsedMs,
                    correct=a.correct,
                    answered_at=_naive(a.answeredAt),
                )
            )
        if session.report is not None:
            r = session.report
            db.add(
                ReportModel(
                    session_id=session.sessionId,
                    summary=r.summary,
                    summary_source=r.summarySource,
                    weak_points=[w.model_dump() for w in r.weakPoints],
                    correct_count=r.correctCount,
                    score_pct=r.scorePct,
                    duration_ms=r.durationMs,
                    generated_at=_naive(r.generatedAt),
                    prompt_version=r.promptVersion,
                )
            )

    @staticmethod
    def _apply_session_fields(row: SessionModel, session: Session, user_id: str) -> None:
        row.user_id = user_id
        row.request_id = session.requestId
        row.topic = session.topic
        row.difficulty = session.difficulty
        row.requested_count = session.requestedCount
        row.actual_count = session.actualCount
        row.status = session.status
        row.source_type = session.source
        row.source_knowledge_points = session.knowledgePoints or None
        row.duration_ms = session.durationMs
        row.model = session.model
        row.prompt_version = session.promptVersion
        row.prompt_tokens = session.usage.promptTokens
        row.completion_tokens = session.usage.completionTokens
        row.total_tokens = session.usage.totalTokens
        row.failure_stage = session.failure.stage if session.failure else None
        row.failure_code = session.failure.code if session.failure else None
        row.failure_message = session.failure.message if session.failure else None
        row.created_at = _naive(session.createdAt)
        row.updated_at = _naive(session.updatedAt)
        row.report_generated_at = _naive(session.reportGeneratedAt)

    @staticmethod
    def _to_schema(
        row: SessionModel,
        openid: str,
        q_rows: list[QuestionModel],
        a_rows: list[AnswerModel],
        r_row: ReportModel | None,
    ) -> Session:
        questions = [
            Question(
                id=qr.question_id,
                index=qr.seq,
                type=qr.type,
                stem=qr.stem,
                options=[Option(**o) for o in qr.options],
                answerKey=qr.answer_key,
                explanation=qr.explanation,
                knowledgePoint=qr.knowledge_point,
                source=qr.source,
            )
            for qr in q_rows
        ]
        answers = [
            Answer(
                questionId=ar.question_id,
                selectedKey=ar.selected_key,
                elapsedMs=ar.elapsed_ms,
                correct=bool(ar.correct),
                answeredAt=_aware(ar.answered_at),
            )
            for ar in a_rows
        ]
        report = None
        if r_row is not None:
            report = Report(
                summary=list(r_row.summary),
                summarySource=r_row.summary_source,
                weakPoints=[WeakPoint(**w) for w in r_row.weak_points],
                correctCount=r_row.correct_count,
                scorePct=r_row.score_pct,
                durationMs=r_row.duration_ms,
                generatedAt=_aware(r_row.generated_at),
                promptVersion=r_row.prompt_version,
            )
        failure = None
        if row.failure_stage or row.failure_code:
            failure = Failure(
                stage=row.failure_stage or "",
                code=row.failure_code or "",
                message=row.failure_message or "",
            )
        return Session(
            sessionId=row.session_id,
            ownerOpenid=openid,
            requestId=row.request_id,
            topic=row.topic,
            difficulty=row.difficulty,
            requestedCount=row.requested_count,
            actualCount=row.actual_count,
            status=row.status,
            source=row.source_type,
            knowledgePoints=list(row.source_knowledge_points or []),
            questions=questions,
            answers=answers,
            report=report,
            durationMs=row.duration_ms,
            model=row.model,
            promptVersion=row.prompt_version,
            usage=Usage(
                promptTokens=row.prompt_tokens,
                completionTokens=row.completion_tokens,
                totalTokens=row.total_tokens,
            ),
            failure=failure,
            createdAt=_aware(row.created_at),
            updatedAt=_aware(row.updated_at),
            reportGeneratedAt=_aware(row.report_generated_at),
        )

    # ---------- SessionStore 协议 ----------
    async def create(self, session: Session) -> None:
        async with self.sessionmaker() as db:
            async with db.begin():
                now = _naive(session.createdAt) or _naive(datetime.now(UTC))
                user = await self._get_or_create_user(db, session.ownerOpenid, now)
                row = SessionModel(
                    session_id=session.sessionId,
                    user_id=user.user_id,
                    request_id=session.requestId,
                    topic=session.topic,
                    difficulty=session.difficulty,
                    requested_count=session.requestedCount,
                    actual_count=session.actualCount,
                    status=session.status,
                    created_at=now,
                    updated_at=_naive(session.updatedAt) or now,
                )
                self._apply_session_fields(row, session, user.user_id)
                db.add(row)
                await db.flush()
                self._add_children(db, session)

    async def get(self, session_id: str) -> Session | None:
        async with self.sessionmaker() as db:
            row = (
                await db.execute(
                    select(SessionModel).where(
                        SessionModel.session_id == session_id,
                        SessionModel.deleted_at.is_(None),
                    )
                )
            ).scalar_one_or_none()
            if row is None:
                return None
            user = (await db.execute(select(User).where(User.user_id == row.user_id))).scalar_one_or_none()
            openid = user.openid if user is not None else ""
            q_rows = list(
                (
                    await db.execute(
                        select(QuestionModel)
                        .where(QuestionModel.session_id == session_id)
                        .order_by(QuestionModel.seq)
                    )
                )
                .scalars()
                .all()
            )
            a_rows = list(
                (
                    await db.execute(
                        select(AnswerModel).where(AnswerModel.session_id == session_id).order_by(AnswerModel.id)
                    )
                )
                .scalars()
                .all()
            )
            r_row = (
                await db.execute(select(ReportModel).where(ReportModel.session_id == session_id))
            ).scalar_one_or_none()
            return self._to_schema(row, openid, q_rows, a_rows, r_row)

    async def save(self, session: Session) -> None:
        async with self.sessionmaker() as db:
            async with db.begin():
                row = (
                    await db.execute(
                        select(SessionModel).where(SessionModel.session_id == session.sessionId).with_for_update()
                    )
                ).scalar_one_or_none()
                if row is None:
                    raise KeyError(session.sessionId)
                now = _naive(session.updatedAt) or _naive(datetime.now(UTC))
                user = await self._get_or_create_user(db, session.ownerOpenid, now)
                self._apply_session_fields(row, session, user.user_id)
                await db.execute(delete(QuestionModel).where(QuestionModel.session_id == session.sessionId))
                await db.execute(delete(AnswerModel).where(AnswerModel.session_id == session.sessionId))
                await db.execute(delete(ReportModel).where(ReportModel.session_id == session.sessionId))
                await db.flush()
                self._add_children(db, session)

    async def find_by_request_id(self, openid: str, request_id: str) -> Session | None:
        async with self.sessionmaker() as db:
            user = (await db.execute(select(User).where(User.openid == openid))).scalar_one_or_none()
            if user is None:
                return None
            row = (
                await db.execute(
                    select(SessionModel).where(
                        SessionModel.user_id == user.user_id,
                        SessionModel.request_id == request_id,
                        SessionModel.deleted_at.is_(None),
                    )
                )
            ).scalar_one_or_none()
            if row is None:
                return None
            session_id = row.session_id
        return await self.get(session_id)

    async def append_ai_log(self, log: AiCallLog) -> None:
        async with self.sessionmaker() as db:
            async with db.begin():
                user_id = (
                    await db.execute(select(SessionModel.user_id).where(SessionModel.session_id == log.sessionId))
                ).scalar_one_or_none()
                db.add(
                    AiCallLogModel(
                        session_id=log.sessionId,
                        user_id=user_id,
                        owner_openid_tail=log.ownerOpenidTail,
                        purpose=log.purpose,
                        attempt=log.attempt,
                        model=log.model,
                        prompt_version=log.promptVersion,
                        latency_ms=log.latencyMs,
                        prompt_tokens=log.usage.promptTokens,
                        completion_tokens=log.usage.completionTokens,
                        total_tokens=log.usage.totalTokens,
                        outcome=log.outcome,
                        error_code=log.errorCode,
                        created_at=_naive(log.createdAt) or _naive(datetime.now(UTC)),
                    )
                )

    # ---------- 额度（每日 3 组） ----------
    @staticmethod
    async def _count_active(
        db: AsyncSession,
        start: datetime,
        end: datetime,
        stale_before: datetime,
        user_id: str | None = None,
    ) -> int:
        """统计 [start, end) 内"占用中"的会话数（ready/completed/reported + 未过期的 generating）。

        user_id 为 None 时统计全局（用于运维日上限）。
        """
        conds = [SessionModel.created_at >= start, SessionModel.created_at < end]
        if user_id is not None:
            conds.append(SessionModel.user_id == user_id)
        stmt = (
            select(func.count())
            .select_from(SessionModel)
            .where(
                *conds,
                or_(
                    SessionModel.status.in_(["ready", "completed", "reported"]),
                    and_(SessionModel.status == "generating", SessionModel.created_at >= stale_before),
                ),
            )
        )
        return int((await db.execute(stmt)).scalar() or 0)

    @staticmethod
    async def _count_used(
        db: AsyncSession,
        user_id: str,
        day_start: datetime,
        day_end: datetime,
        stale_before: datetime,
        *,
        lock: bool = False,
    ) -> int:
        if lock:
            # 锁定读（FOR UPDATE）读取最新已提交数据，避免 REPEATABLE READ 快照导致并发超额
            rows = (
                await db.execute(
                    select(SessionModel.status, SessionModel.created_at)
                    .where(
                        SessionModel.user_id == user_id,
                        SessionModel.created_at >= day_start,
                        SessionModel.created_at < day_end,
                    )
                    .with_for_update()
                )
            ).all()
            count = 0
            for status, created_at in rows:
                if status in ("ready", "completed", "reported") or (
                    status == "generating" and created_at >= stale_before
                ):
                    count += 1
            return count
        stmt = (
            select(func.count())
            .select_from(SessionModel)
            .where(
                SessionModel.user_id == user_id,
                SessionModel.created_at >= day_start,
                SessionModel.created_at < day_end,
                or_(
                    SessionModel.status.in_(["ready", "completed", "reported"]),
                    and_(SessionModel.status == "generating", SessionModel.created_at >= stale_before),
                ),
            )
        )
        return int((await db.execute(stmt)).scalar() or 0)

    async def count_quota_used(
        self,
        openid: str,
        day_start: datetime,
        day_end: datetime,
        stale_before: datetime,
    ) -> int:
        async with self.sessionmaker() as db:
            user = (await db.execute(select(User).where(User.openid == openid))).scalar_one_or_none()
            if user is None:
                return 0
            return await self._count_used(
                db, user.user_id, _naive(day_start), _naive(day_end), _naive(stale_before)
            )

    async def reserve_generation(
        self,
        openid: str,
        session: Session,
        day_start: datetime,
        day_end: datetime,
        stale_before: datetime,
        limit: int,
        *,
        hourly_since: datetime | None = None,
        hourly_limit: int | None = None,
        daily_session_cap: int | None = None,
    ) -> int:
        """事务内锁用户行 → 统计占用 → 逐层拦截 → 插入 generating 会话（预占）。

        拦截顺序：每日业务额度（QUOTA_EXCEEDED）→ 单 openid 每小时上限（RATE_LIMITED）→ 全局每日上限（RATE_LIMITED）。
        hourly_since / hourly_limit / daily_session_cap 传 None 时跳过对应检查（兼容直调）。
        返回预占后的当日已用组数（used + 1）。
        """
        async with self.sessionmaker() as db:
            async with db.begin():
                now = _naive(session.createdAt) or _naive(datetime.now(UTC))
                user = await self._get_or_create_user(db, openid, now)
                # 行锁串行化同一用户的并发预占
                await db.execute(select(User.id).where(User.user_id == user.user_id).with_for_update())
                used = await self._count_used(
                    db, user.user_id, _naive(day_start), _naive(day_end), _naive(stale_before), lock=True
                )
                if used >= limit:
                    raise AppError(
                        QUOTA_EXCEEDED,
                        f"今日 {limit} 组额度已用完，明天再来",
                        retryable=False,
                        http_status=429,
                    )
                if hourly_since is not None and hourly_limit is not None:
                    hour_used = await self._count_active(
                        db, _naive(hourly_since), now, _naive(stale_before), user_id=user.user_id
                    )
                    if hour_used >= hourly_limit:
                        raise AppError(
                            RATE_LIMITED,
                            "操作太频繁啦，休息一下稍后再试",
                            retryable=True,
                            http_status=429,
                        )
                if daily_session_cap is not None:
                    cap_used = await self._count_active(
                        db, _naive(day_start), _naive(day_end), _naive(stale_before)
                    )
                    if cap_used >= daily_session_cap:
                        raise AppError(
                            RATE_LIMITED,
                            "今日生成任务已达上限，请稍后再试",
                            retryable=True,
                            http_status=429,
                        )
                row = SessionModel(
                    session_id=session.sessionId,
                    user_id=user.user_id,
                    request_id=session.requestId,
                    topic=session.topic,
                    difficulty=session.difficulty,
                    requested_count=session.requestedCount,
                    actual_count=session.actualCount,
                    status=session.status,
                    created_at=now,
                    updated_at=_naive(session.updatedAt) or now,
                )
                self._apply_session_fields(row, session, user.user_id)
                db.add(row)
                await db.flush()
                return used + 1

    # ---------- 统计概览 ----------
    async def get_totals(self, openid: str) -> dict:
        async with self.sessionmaker() as db:
            user = (await db.execute(select(User).where(User.openid == openid))).scalar_one_or_none()
            if user is None:
                return {"totalSessions": 0, "totalAnswers": 0, "correctAnswers": 0, "wrongCount": 0}
            total_sessions = int(
                (
                    await db.execute(
                        select(func.count())
                        .select_from(SessionModel)
                        .where(
                            SessionModel.user_id == user.user_id,
                            SessionModel.status == "reported",
                            SessionModel.deleted_at.is_(None),
                        )
                    )
                ).scalar()
                or 0
            )
            ans_row = (
                await db.execute(
                    select(
                        func.count(AnswerModel.id),
                        func.coalesce(func.sum(case((AnswerModel.correct.is_(True), 1), else_=0)), 0),
                    )
                    .select_from(AnswerModel)
                    .join(SessionModel, SessionModel.session_id == AnswerModel.session_id)
                    .where(SessionModel.user_id == user.user_id, SessionModel.deleted_at.is_(None))
                )
            ).first()
            total_answers = int(ans_row[0] or 0) if ans_row else 0
            correct_answers = int(ans_row[1] or 0) if ans_row else 0
            wrong_count = int(
                (
                    await db.execute(
                        select(func.count(func.distinct(QuestionModel.stem)))
                        .select_from(AnswerModel)
                        .join(
                            QuestionModel,
                            and_(
                                AnswerModel.session_id == QuestionModel.session_id,
                                AnswerModel.question_id == QuestionModel.question_id,
                            ),
                        )
                        .join(SessionModel, SessionModel.session_id == AnswerModel.session_id)
                        .where(
                            SessionModel.user_id == user.user_id,
                            AnswerModel.correct.is_(False),
                            SessionModel.deleted_at.is_(None),
                        )
                    )
                ).scalar()
                or 0
            )
            return {
                "totalSessions": total_sessions,
                "totalAnswers": total_answers,
                "correctAnswers": correct_answers,
                "wrongCount": wrong_count,
            }

    # ---------- 学习记录列表 ----------
    async def list_reported(self, openid: str, limit: int, cursor: str | None) -> tuple[list[dict], str | None]:
        limit = max(1, min(int(limit), 50))
        async with self.sessionmaker() as db:
            finished_expr = func.coalesce(SessionModel.report_generated_at, SessionModel.created_at)
            stmt = (
                select(
                    SessionModel.session_id,
                    SessionModel.topic,
                    SessionModel.difficulty,
                    SessionModel.actual_count,
                    SessionModel.id,
                    ReportModel.correct_count,
                    ReportModel.score_pct,
                    ReportModel.duration_ms,
                    finished_expr.label("finished_at"),
                )
                .join(ReportModel, ReportModel.session_id == SessionModel.session_id)
                .join(User, User.user_id == SessionModel.user_id)
                .where(
                    User.openid == openid,
                    SessionModel.status == "reported",
                    SessionModel.deleted_at.is_(None),
                )
            )
            if cursor:
                micros, row_id = decode_cursor(cursor)
                cursor_dt = datetime.fromtimestamp(micros / 1_000_000, tz=UTC).replace(tzinfo=None)
                stmt = stmt.where(
                    or_(
                        finished_expr < cursor_dt,
                        and_(finished_expr == cursor_dt, SessionModel.id < row_id),
                    )
                )
            stmt = stmt.order_by(finished_expr.desc(), SessionModel.id.desc()).limit(limit + 1)
            rows = list((await db.execute(stmt)).all())
            has_more = len(rows) > limit
            rows = rows[:limit]
            items = [
                {
                    "sessionId": r.session_id,
                    "topic": r.topic,
                    "difficulty": r.difficulty,
                    "total": r.actual_count,
                    "correctCount": r.correct_count,
                    "scorePct": r.score_pct,
                    "durationMs": r.duration_ms,
                    "finishedAt": _iso_z(_aware(r.finished_at)),
                }
                for r in rows
            ]
            next_cursor = None
            if has_more and rows:
                last = rows[-1]
                next_cursor = encode_cursor(_aware(last.finished_at), last.id)
            return items, next_cursor

    # ---------- 学习分析：趋势 / 薄弱点 ----------
    async def get_trend(self, openid: str, limit: int = 8) -> list[dict]:
        async with self.sessionmaker() as db:
            finished_expr = func.coalesce(SessionModel.report_generated_at, SessionModel.created_at)
            stmt = (
                select(
                    SessionModel.session_id,
                    SessionModel.id,
                    ReportModel.score_pct,
                    finished_expr.label("finished_at"),
                )
                .join(ReportModel, ReportModel.session_id == SessionModel.session_id)
                .join(User, User.user_id == SessionModel.user_id)
                .where(
                    User.openid == openid,
                    SessionModel.status == "reported",
                    SessionModel.deleted_at.is_(None),
                )
                .order_by(finished_expr.desc(), SessionModel.id.desc())
                .limit(limit)
            )
            rows = list((await db.execute(stmt)).all())
            rows.reverse()
            return [
                {
                    "sessionId": r.session_id,
                    "scorePct": r.score_pct,
                    "finishedAt": _iso_z(_aware(r.finished_at)),
                }
                for r in rows
            ]

    async def get_weak_points(self, openid: str, limit: int = 5) -> list[dict]:
        async with self.sessionmaker() as db:
            stmt = (
                select(QuestionModel.knowledge_point, func.count().label("cnt"))
                .select_from(AnswerModel)
                .join(
                    QuestionModel,
                    and_(
                        AnswerModel.session_id == QuestionModel.session_id,
                        AnswerModel.question_id == QuestionModel.question_id,
                    ),
                )
                .join(SessionModel, SessionModel.session_id == AnswerModel.session_id)
                .join(User, User.user_id == SessionModel.user_id)
                .where(
                    User.openid == openid,
                    AnswerModel.correct.is_(False),
                    QuestionModel.knowledge_point != "",
                    SessionModel.deleted_at.is_(None),
                )
                .group_by(QuestionModel.knowledge_point)
                .order_by(func.count().desc(), QuestionModel.knowledge_point.asc())
                .limit(limit)
            )
            rows = (await db.execute(stmt)).all()
            return [{"knowledgePoint": r.knowledge_point, "wrongCount": int(r.cnt)} for r in rows]

    async def get_practiced_knowledge_points(self, openid: str) -> list[str]:
        async with self.sessionmaker() as db:
            rows = (
                await db.execute(
                    select(QuestionModel.knowledge_point)
                    .distinct()
                    .select_from(AnswerModel)
                    .join(
                        QuestionModel,
                        and_(
                            AnswerModel.session_id == QuestionModel.session_id,
                            AnswerModel.question_id == QuestionModel.question_id,
                        ),
                    )
                    .join(SessionModel, SessionModel.session_id == AnswerModel.session_id)
                    .join(User, User.user_id == SessionModel.user_id)
                    .where(
                        User.openid == openid,
                        QuestionModel.knowledge_point != "",
                        SessionModel.deleted_at.is_(None),
                    )
                )
            ).all()
            return [row.knowledge_point for row in rows]

    async def get_knowledge_trends(
        self,
        openid: str,
        knowledge_points: list[str],
        limit: int = 8,
    ) -> list[dict]:
        """每个知识点最近 N 次已报告会话内该知识点的正确率（旧→新）。"""
        kps = list(dict.fromkeys(kp for kp in knowledge_points if kp))
        if not kps:
            return []
        async with self.sessionmaker() as db:
            finished_expr = func.coalesce(SessionModel.report_generated_at, SessionModel.created_at)
            stmt = (
                select(
                    QuestionModel.knowledge_point,
                    SessionModel.session_id,
                    SessionModel.id,
                    AnswerModel.correct,
                    finished_expr.label("finished_at"),
                )
                .select_from(AnswerModel)
                .join(
                    QuestionModel,
                    and_(
                        AnswerModel.session_id == QuestionModel.session_id,
                        AnswerModel.question_id == QuestionModel.question_id,
                    ),
                )
                .join(SessionModel, SessionModel.session_id == AnswerModel.session_id)
                .join(User, User.user_id == SessionModel.user_id)
                .where(
                    User.openid == openid,
                    SessionModel.status == "reported",
                    SessionModel.deleted_at.is_(None),
                    QuestionModel.knowledge_point.in_(kps),
                )
                .order_by(finished_expr.desc(), SessionModel.id.desc())
            )
            rows = (await db.execute(stmt)).all()
        session_order: dict[str, list[str]] = {}
        aggregates: dict[tuple[str, str], dict] = {}
        for row in rows:
            kp = row.knowledge_point
            session_key = (kp, row.session_id)
            if session_key not in aggregates:
                order = session_order.setdefault(kp, [])
                if len(order) >= limit:
                    continue
                order.append(row.session_id)
                aggregates[session_key] = {
                    "correct": 0,
                    "total": 0,
                    "finishedAt": _iso_z(_aware(row.finished_at)),
                }
            aggregates[session_key]["total"] += 1
            if row.correct:
                aggregates[session_key]["correct"] += 1
        result: list[dict] = []
        for kp in kps:
            points = []
            for session_id in reversed(session_order.get(kp, [])):
                aggregate = aggregates[(kp, session_id)]
                points.append(
                    {
                        "sessionId": session_id,
                        "scorePct": score_pct(aggregate["correct"], aggregate["total"]),
                        "finishedAt": aggregate["finishedAt"],
                    }
                )
            result.append({"knowledgePoint": kp, "points": points})
        return result

    # ---------- 错题本 ----------
    async def get_wrong_items(self, openid: str) -> dict:
        async with self.sessionmaker() as db:
            stmt = (
                select(
                    AnswerModel.session_id,
                    AnswerModel.question_id,
                    AnswerModel.selected_key,
                    AnswerModel.answered_at,
                    QuestionModel.stem,
                    QuestionModel.options,
                    QuestionModel.answer_key,
                    QuestionModel.knowledge_point,
                    SessionModel.topic,
                )
                .select_from(AnswerModel)
                .join(
                    QuestionModel,
                    and_(
                        AnswerModel.session_id == QuestionModel.session_id,
                        AnswerModel.question_id == QuestionModel.question_id,
                    ),
                )
                .join(SessionModel, SessionModel.session_id == AnswerModel.session_id)
                .join(User, User.user_id == SessionModel.user_id)
                .where(
                    User.openid == openid,
                    AnswerModel.correct.is_(False),
                    SessionModel.deleted_at.is_(None),
                )
                .order_by(AnswerModel.answered_at.desc(), AnswerModel.id.desc())
            )
            rows = (await db.execute(stmt)).all()
            dismissals = {
                row.stem_hash: row.dismissed_at
                for row in (
                    await db.execute(
                        select(WrongbookDismissalModel.stem_hash, WrongbookDismissalModel.dismissed_at)
                        .join(User, User.user_id == WrongbookDismissalModel.user_id)
                        .where(User.openid == openid)
                    )
                ).all()
            }
            latest_wrong: dict[str, datetime] = {}
            for row in rows:
                key = (row.stem or "").strip()
                latest_wrong.setdefault(key, row.answered_at)
            hidden_stems = {
                key
                for key, answered_at in latest_wrong.items()
                if (dismissed_at := dismissals.get(_stem_hash(key))) is not None
                and answered_at <= dismissed_at
            }
            agg: dict[str, dict] = {}
            order: list[str] = []
            for r in rows:
                key = (r.stem or "").strip()
                if key in hidden_stems:
                    continue
                if key not in agg:
                    correct_text = next((o.get("text", "") for o in r.options if o.get("key") == r.answer_key), "")
                    agg[key] = {
                        "sessionId": r.session_id,
                        "questionId": r.question_id,
                        "stem": r.stem,
                        "selectedKey": r.selected_key,
                        "correctKey": r.answer_key,
                        "correctText": correct_text,
                        "knowledgePoint": r.knowledge_point,
                        "wrongCount": 0,
                        "answeredAt": _iso_z(_aware(r.answered_at)),
                        "_topic": r.topic,
                    }
                    order.append(key)
                agg[key]["wrongCount"] += 1
            groups: dict[str, dict] = {}
            group_order: list[str] = []
            for key in order:
                item = agg[key]
                topic = item.pop("_topic")
                if topic not in groups:
                    groups[topic] = {"topic": topic, "count": 0, "items": []}
                    group_order.append(topic)
                groups[topic]["items"].append(item)
                groups[topic]["count"] += 1
            return {
                "totalWrong": len(order),
                "topicCount": len(group_order),
                "groups": [groups[t] for t in group_order],
            }

    async def get_wrong_detail(self, openid: str, session_id: str, question_id: str) -> dict | None:
        async with self.sessionmaker() as db:
            q_join = and_(
                AnswerModel.session_id == QuestionModel.session_id,
                AnswerModel.question_id == QuestionModel.question_id,
            )
            row = (
                await db.execute(
                    select(
                        AnswerModel.selected_key,
                        AnswerModel.answered_at,
                        QuestionModel.stem,
                        QuestionModel.options,
                        QuestionModel.answer_key,
                        QuestionModel.explanation,
                        QuestionModel.knowledge_point,
                        QuestionModel.type,
                        SessionModel.topic,
                    )
                    .select_from(AnswerModel)
                    .join(QuestionModel, q_join)
                    .join(SessionModel, SessionModel.session_id == AnswerModel.session_id)
                    .join(User, User.user_id == SessionModel.user_id)
                    .where(
                        User.openid == openid,
                        AnswerModel.session_id == session_id,
                        AnswerModel.question_id == question_id,
                        AnswerModel.correct.is_(False),
                        SessionModel.deleted_at.is_(None),
                    )
                )
            ).first()
            if row is None:
                return None
            dismissed_at = (
                await db.execute(
                    select(WrongbookDismissalModel.dismissed_at)
                    .join(User, User.user_id == WrongbookDismissalModel.user_id)
                    .where(User.openid == openid, WrongbookDismissalModel.stem_hash == _stem_hash(row.stem))
                )
            ).scalar_one_or_none()
            if dismissed_at is not None:
                latest = (
                    await db.execute(
                        select(func.max(AnswerModel.answered_at))
                        .select_from(AnswerModel)
                        .join(QuestionModel, q_join)
                        .join(SessionModel, SessionModel.session_id == AnswerModel.session_id)
                        .join(User, User.user_id == SessionModel.user_id)
                        .where(
                            User.openid == openid,
                            AnswerModel.correct.is_(False),
                            QuestionModel.stem == row.stem,
                            SessionModel.deleted_at.is_(None),
                        )
                    )
                ).scalar_one_or_none()
                if latest is not None and latest <= dismissed_at:
                    return None
            wrong_count = int(
                (
                    await db.execute(
                        select(func.count())
                        .select_from(AnswerModel)
                        .join(QuestionModel, q_join)
                        .join(SessionModel, SessionModel.session_id == AnswerModel.session_id)
                        .join(User, User.user_id == SessionModel.user_id)
                        .where(
                            User.openid == openid,
                            AnswerModel.correct.is_(False),
                            QuestionModel.stem == row.stem,
                            SessionModel.deleted_at.is_(None),
                        )
                    )
                ).scalar()
                or 0
            )
            return {
                "sessionId": session_id,
                "questionId": question_id,
                "topic": row.topic,
                "type": row.type,
                "stem": row.stem,
                "options": row.options,
                "selectedKey": row.selected_key,
                "correctKey": row.answer_key,
                "correct": False,
                "explanation": row.explanation,
                "knowledgePoint": row.knowledge_point,
                "wrongCount": wrong_count,
                "answeredAt": _iso_z(_aware(row.answered_at)),
            }

    async def dismiss_wrong_items(self, openid: str, items: list[tuple[str, str]]) -> int:
        """记录用户对错题本卡片的隐藏；不修改答案、错题本之外的统计或记录。"""
        pairs = list(dict.fromkeys(items))
        if not pairs:
            return 0
        now = _naive(datetime.now(UTC))
        async with self.sessionmaker() as db:
            async with db.begin():
                rows = (
                    await db.execute(
                        select(QuestionModel.stem, SessionModel.user_id)
                        .select_from(AnswerModel)
                        .join(
                            QuestionModel,
                            and_(
                                AnswerModel.session_id == QuestionModel.session_id,
                                AnswerModel.question_id == QuestionModel.question_id,
                            ),
                        )
                        .join(SessionModel, SessionModel.session_id == AnswerModel.session_id)
                        .join(User, User.user_id == SessionModel.user_id)
                        .where(
                            User.openid == openid,
                            AnswerModel.correct.is_(False),
                            SessionModel.deleted_at.is_(None),
                            tuple_(AnswerModel.session_id, AnswerModel.question_id).in_(pairs),
                        )
                    )
                ).all()
                if not rows:
                    return 0
                stems = sorted({(row.stem or "").strip() for row in rows if (row.stem or "").strip()})
                if not stems:
                    return 0
                user_id = rows[0].user_id
                table = WrongbookDismissalModel.__table__
                stmt = mysql_insert(table).values(
                    [
                        {"user_id": user_id, "stem_hash": _stem_hash(stem), "dismissed_at": now}
                        for stem in stems
                    ]
                )
                stmt = stmt.on_duplicate_key_update(dismissed_at=stmt.inserted.dismissed_at)
                await db.execute(stmt)
                return len(stems)

    # ---------- 分享快照 ----------
    @staticmethod
    def _share_to_dict(row: ShareSnapshotModel) -> dict:
        return {
            "shareId": row.share_id,
            "nickname": row.nickname,
            "topic": row.topic,
            "difficulty": row.difficulty,
            "total": row.total,
            "correctCount": row.correct_count,
            "scorePct": row.score_pct,
            "durationMs": row.duration_ms,
            "finishedAt": _iso_z(_aware(row.finished_at)),
            "summary": list(row.summary),
            "summarySource": row.summary_source,
        }

    async def get_share_by_session(self, session_id: str) -> dict | None:
        async with self.sessionmaker() as db:
            row = (
                await db.execute(
                    select(ShareSnapshotModel)
                    .join(SessionModel, SessionModel.session_id == ShareSnapshotModel.session_id)
                    .where(
                        ShareSnapshotModel.session_id == session_id,
                        SessionModel.deleted_at.is_(None),
                    )
                )
            ).scalar_one_or_none()
            return self._share_to_dict(row) if row is not None else None

    async def get_share(self, share_id: str) -> dict | None:
        async with self.sessionmaker() as db:
            row = (
                await db.execute(
                    select(ShareSnapshotModel)
                    .join(SessionModel, SessionModel.session_id == ShareSnapshotModel.session_id)
                    .where(
                        ShareSnapshotModel.share_id == share_id,
                        SessionModel.deleted_at.is_(None),
                    )
                )
            ).scalar_one_or_none()
            return self._share_to_dict(row) if row is not None else None

    async def create_share(self, snapshot: dict) -> str:
        async with self.sessionmaker() as db:
            try:
                async with db.begin():
                    existing = (
                        await db.execute(
                            select(ShareSnapshotModel).where(
                                ShareSnapshotModel.session_id == snapshot["session_id"]
                            )
                        )
                    ).scalar_one_or_none()
                    if existing is not None:
                        return existing.share_id
                    row = ShareSnapshotModel(
                        share_id=snapshot["share_id"],
                        session_id=snapshot["session_id"],
                        user_id=snapshot["user_id"],
                        nickname=snapshot["nickname"],
                        topic=snapshot["topic"],
                        difficulty=snapshot["difficulty"],
                        total=snapshot["total"],
                        correct_count=snapshot["correct_count"],
                        score_pct=snapshot["score_pct"],
                        duration_ms=snapshot["duration_ms"],
                        summary=snapshot["summary"],
                        summary_source=snapshot["summary_source"],
                        finished_at=_naive(snapshot["finished_at"]),
                        created_at=_naive(snapshot["created_at"]),
                    )
                    db.add(row)
                    await db.flush()
                    return row.share_id
            except IntegrityError:
                async with self.sessionmaker() as db2:
                    existing = (
                        await db2.execute(
                            select(ShareSnapshotModel).where(
                                ShareSnapshotModel.session_id == snapshot["session_id"]
                            )
                        )
                    ).scalar_one()
                    return existing.share_id
