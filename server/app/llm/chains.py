"""LangChain 链：出题链与报告链（ChatDeepSeek + with_structured_output(json_mode)）。"""

from langchain_core.prompts import ChatPromptTemplate

from app.llm.client import LLM_MAX_TOKENS_GENERATE, LLM_MAX_TOKENS_REPORT, create_chat_model
from app.llm.prompts import (
    QUIZ_HUMAN_PROMPT,
    QUIZ_SYSTEM_PROMPT,
    REPORT_HUMAN_PROMPT,
    REPORT_SYSTEM_PROMPT,
)
from app.schemas.llm import QuizLLMOutput, ReportSummary


def build_quiz_chain():
    model = create_chat_model(max_tokens=LLM_MAX_TOKENS_GENERATE)
    structured = model.with_structured_output(QuizLLMOutput, method="json_mode", include_raw=True)
    prompt = ChatPromptTemplate.from_messages(
        [("system", QUIZ_SYSTEM_PROMPT), ("human", QUIZ_HUMAN_PROMPT)]
    ).partial(weak_instruction="")
    return prompt | structured


def build_report_chain():
    model = create_chat_model(max_tokens=LLM_MAX_TOKENS_REPORT, timeout_s=15)
    structured = model.with_structured_output(ReportSummary, method="json_mode", include_raw=True)
    prompt = ChatPromptTemplate.from_messages(
        [("system", REPORT_SYSTEM_PROMPT), ("human", REPORT_HUMAN_PROMPT)]
    )
    return prompt | structured


def run_quiz_chain(payload: dict) -> dict:
    """同步调用出题链（由服务层放到线程池执行）。返回 {raw, parsed, parsing_error}。"""
    return build_quiz_chain().invoke(payload)


def run_report_chain(payload: dict) -> dict:
    return build_report_chain().invoke(payload)
