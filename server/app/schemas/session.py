"""会话 / 题目 / 作答 / 报告 / AI 调用日志的数据模型（与方案 §4.3 对齐）。"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Difficulty = Literal["easy", "medium", "hard"]
SessionStatus = Literal["generating", "ready", "completed", "reported", "failed"]


class Option(BaseModel):
    key: str
    text: str


class Question(BaseModel):
    id: str
    index: int
    type: Literal["single", "judge"]
    stem: str
    options: list[Option]
    answerKey: str
    explanation: str
    knowledgePoint: str
    source: dict | None = None


class Answer(BaseModel):
    questionId: str
    selectedKey: str
    elapsedMs: int
    correct: bool
    answeredAt: datetime


class WeakPoint(BaseModel):
    knowledgePoint: str
    wrongCount: int


class Report(BaseModel):
    summary: list[str]
    summarySource: Literal["ai", "fallback"]
    weakPoints: list[WeakPoint]
    correctCount: int
    scorePct: int
    durationMs: int
    generatedAt: datetime
    promptVersion: str


class Usage(BaseModel):
    promptTokens: int = 0
    completionTokens: int = 0
    totalTokens: int = 0


class Failure(BaseModel):
    stage: str
    code: str
    message: str


class AiCallLog(BaseModel):
    sessionId: str
    ownerOpenidTail: str
    purpose: Literal["generate", "report"]
    attempt: int
    model: str
    promptVersion: str
    latencyMs: int
    usage: Usage = Field(default_factory=Usage)
    outcome: str
    errorCode: str | None = None
    createdAt: datetime


class Session(BaseModel):
    sessionId: str
    ownerOpenid: str
    requestId: str
    topic: str
    difficulty: Difficulty = "medium"
    requestedCount: int = 5
    actualCount: int = 0
    status: SessionStatus = "generating"
    source: Literal["topic", "weak_points"] = "topic"
    knowledgePoints: list[str] = Field(default_factory=list)
    questions: list[Question] = Field(default_factory=list)
    answers: list[Answer] = Field(default_factory=list)
    report: Report | None = None
    durationMs: int | None = None
    model: str = ""
    promptVersion: str = ""
    usage: Usage = Field(default_factory=Usage)
    failure: Failure | None = None
    createdAt: datetime
    updatedAt: datetime
    reportGeneratedAt: datetime | None = None
