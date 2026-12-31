"""API 请求 / 响应 Pydantic 模型（方案 §4.4）。"""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.user import UserProfile


class LoginRequest(BaseModel):
    code: str = Field(min_length=1, max_length=512)


class LoginData(BaseModel):
    token: str
    expiresIn: int
    user: UserProfile | None = None


class StartQuizRequest(BaseModel):
    requestId: str = Field(min_length=1, max_length=64)
    topic: str = ""
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    count: Literal[5, 10] = 5
    source: Literal["topic", "weak_points"] = "topic"
    knowledgePoints: list[str] = Field(default_factory=list)


class SubmitAnswerRequest(BaseModel):
    questionId: str
    selectedKey: str
    elapsedMs: int = 0


class WrongQuestionRef(BaseModel):
    sessionId: str = Field(min_length=1, max_length=32)
    questionId: str = Field(min_length=1, max_length=16)


class RemoveWrongQuestionsRequest(BaseModel):
    items: list[WrongQuestionRef] = Field(min_length=1, max_length=500)
