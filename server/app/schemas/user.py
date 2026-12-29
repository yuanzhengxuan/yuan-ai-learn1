"""用户 / 额度 / 统计 响应模型。"""

from pydantic import BaseModel


class UserProfile(BaseModel):
    userId: str
    nickname: str
    avatarUrl: str = ""


class QuotaInfo(BaseModel):
    limit: int
    used: int
    remaining: int
    resetAt: str


class StatsOverview(BaseModel):
    totalSessions: int = 0
    totalAnswers: int = 0
    correctRate: int = 0
    wrongCount: int = 0
