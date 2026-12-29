"""domain/stats 单元测试：正确率与概览聚合。"""

from app.domain.stats import correct_rate, overview


def test_correct_rate_rounding_and_zero():
    assert correct_rate(0, 0) == 0
    assert correct_rate(3, 4) == 75
    assert correct_rate(1, 3) == 33
    assert correct_rate(2, 3) == 67
    assert correct_rate(5, 5) == 100


def test_overview_builds_display_fields():
    totals = {"totalSessions": 12, "totalAnswers": 68, "correctAnswers": 49, "wrongCount": 8}
    out = overview(totals)
    assert out == {"totalSessions": 12, "totalAnswers": 68, "correctRate": 72, "wrongCount": 8}
