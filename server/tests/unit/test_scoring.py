"""domain/scoring.py · 计分 / 用时 / 薄弱点单元测试（TDD）。"""

from datetime import UTC, datetime

from app.domain.scoring import clamp_elapsed, duration_ms, is_correct, score_pct, weak_points
from app.schemas.session import Answer, Option, Question


def _q(qid, kp):
    return Question(
        id=qid,
        index=0,
        type="single",
        stem="题干内容测试？",
        options=[Option(key="A", text="甲"), Option(key="B", text="乙"), Option(key="C", text="丙"), Option(key="D", text="丁")],
        answerKey="A",
        explanation="解析",
        knowledgePoint=kp,
    )


def _a(qid, correct=True, elapsed=1000):
    return Answer(questionId=qid, selectedKey="A", elapsedMs=elapsed, correct=correct, answeredAt=datetime.now(UTC))


def test_clamp_elapsed():
    assert clamp_elapsed(-5) == 0
    assert clamp_elapsed(1234) == 1234
    assert clamp_elapsed(600001) == 600000


def test_is_correct():
    assert is_correct("B", "B") is True
    assert is_correct("A", "B") is False


def test_score_pct_rounding():
    assert score_pct(4, 5) == 80
    assert score_pct(2, 5) == 40
    assert score_pct(1, 3) == 33
    assert score_pct(2, 3) == 67
    assert score_pct(1, 8) == 13
    assert score_pct(5, 8) == 63
    assert score_pct(0, 0) == 0


def test_duration_ms_sums_answers():
    answers = [_a("q1", elapsed=1000), _a("q2", elapsed=2500)]
    assert duration_ms(answers) == 3500
    assert duration_ms([]) == 0


def test_weak_points_grouped_and_sorted_and_limited():
    qs = [_q("q1", "甲"), _q("q2", "乙"), _q("q3", "甲"), _q("q4", "丙"), _q("q5", "丁"), _q("q6", "戊"), _q("q7", "己")]
    answers = [
        _a("q1", correct=False),
        _a("q2", correct=False),
        _a("q3", correct=False),
        _a("q4", correct=False),
        _a("q5", correct=False),
        _a("q6", correct=False),
        _a("q7", correct=True),
    ]
    wp = weak_points(qs, answers)
    assert len(wp) == 5
    assert wp[0].knowledgePoint == "甲" and wp[0].wrongCount == 2
    names = [w.knowledgePoint for w in wp]
    assert "己" not in names
    assert len(names) == len(set(names))


def test_weak_points_ignores_empty_kp():
    qs = [_q("q1", ""), _q("q2", "乙")]
    answers = [_a("q1", correct=False), _a("q2", correct=False)]
    wp = weak_points(qs, answers)
    assert [w.knowledgePoint for w in wp] == ["乙"]
