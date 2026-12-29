"""domain/stats.py · 学习统计纯函数（概览 / 趋势 / 薄弱点）。"""

from app.domain.scoring import score_pct


def correct_rate(correct: int, total: int) -> int:
    return score_pct(correct, total)


def overview(totals: dict) -> dict:
    """把存储层的 totals 转为 /users/me 的 stats 结构。"""
    total_answers = int(totals.get("totalAnswers", 0))
    correct_answers = int(totals.get("correctAnswers", 0))
    return {
        "totalSessions": int(totals.get("totalSessions", 0)),
        "totalAnswers": total_answers,
        "correctRate": correct_rate(correct_answers, total_answers),
        "wrongCount": int(totals.get("wrongCount", 0)),
    }
