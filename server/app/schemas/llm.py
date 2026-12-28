"""LLM 输出 Pydantic 模型（与提示词中的 JSON 结构保持同步）。"""

from pydantic import BaseModel, Field


class LLMOption(BaseModel):
    key: str
    text: str


class LLMQuestion(BaseModel):
    type: str
    stem: str
    options: list[LLMOption]
    answerKey: str
    explanation: str
    knowledgePoint: str


class QuizLLMOutput(BaseModel):
    questions: list[LLMQuestion] = Field(default_factory=list)


class ReportSummary(BaseModel):
    summary: list[str] = Field(default_factory=list)
