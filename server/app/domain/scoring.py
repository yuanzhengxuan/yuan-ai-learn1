"""domain/scoring.py · 计分 / 用时 / 薄弱点（纯函数）。"""

from collections import Counter

from app.schemas.session import Answer, Question, WeakPoint

MAX_ELAPSED_MS = 600_000
WEAK_POINT_LIMIT = 5


def clamp_elapsed(ms: int) -> int:
    return max(0, min(int(ms), MAX_ELAPSED_MS))


def is_correct(selected_key: str, answer_key: str) -> bool:
    return selected_key == answer_key


def score_pct(correct_count: int, total: int) -> int:
    if total <= 0:
        return 0
    # 四舍五入（half-up）；Python round() 是银行家舍入，12.5 会得到 12。
    return (int(correct_count) * 200 + int(total)) // (2 * int(total))


def duration_ms(answers: list[Answer]) -> int:
    return sum(clamp_elapsed(a.elapsedMs) for a in answers)


def weak_points(questions: list[Question], answers: list[Answer], limit: int = WEAK_POINT_LIMIT) -> list[WeakPoint]:
    """答错题按 knowledgePoint 聚合，按次数降序取前 5，过滤空值。"""
    kp_by_q = {q.id: (q.knowledgePoint or "").strip() for q in questions}
    counts: Counter[str] = Counter()
    for ans in answers:
        if ans.correct:
            continue
        kp = kp_by_q.get(ans.questionId, "")
        if kp:
            counts[kp] += 1
    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [WeakPoint(knowledgePoint=k, wrongCount=v) for k, v in ordered[:limit]]
