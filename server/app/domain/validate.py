"""domain/validate.py · 输入校验与题目校验 / 去重 / 洗牌（纯函数，不依赖 FastAPI / storage）。"""

import random
from collections import Counter

from app.domain.errors import INVALID_INPUT, AppError
from app.schemas.llm import LLMQuestion
from app.schemas.session import Option, Question

MAX_TOPIC_LEN = 500
MAX_WEAK_POINTS = 3

FORBIDDEN_PHRASES = (
    "以上都对",
    "以上都错",
    "以上皆是",
    "以上皆错",
    "以上均对",
    "以上均错",
    "都不对",
    "都不正确",
    "视情况而定",
)

KEYS_SINGLE = ("A", "B", "C", "D")
KEYS_JUDGE = ("A", "B")

STEM_MIN_LEN = 5
STEM_MAX_LEN = 300
EXPLANATION_MAX_LEN = 200
KNOWLEDGE_POINT_MAX_LEN = 12
SKEW_THRESHOLD = 0.7
SKEW_MIN_QUESTIONS = 4


def validate_topic(raw: str | None) -> str:
    """trim 后 1–500 字符，必须含有效文字（拒绝空 / 纯符号）。"""
    if raw is None:
        raise AppError(INVALID_INPUT, "先写点想学的内容吧，一句话也行")
    topic = raw.strip()
    if not topic:
        raise AppError(INVALID_INPUT, "先写点想学的内容吧，一句话也行")
    if len(topic) > MAX_TOPIC_LEN:
        raise AppError(INVALID_INPUT, f"主题太长了，{MAX_TOPIC_LEN} 字以内就好")
    if not any(ch.isalnum() for ch in topic):
        raise AppError(INVALID_INPUT, "别全是符号呀，写两个字呗")
    return topic


def validate_knowledge_points(raw: list[str] | None) -> list[str]:
    """薄弱点再练：1–3 个非空知识点，trim + 去重，每个 ≤12 字。"""
    items: list[str] = []
    for x in raw or []:
        if not isinstance(x, str):
            raise AppError(INVALID_INPUT, "知识点不合法")
        kp = x.strip()
        if not kp:
            continue
        if len(kp) > KNOWLEDGE_POINT_MAX_LEN:
            raise AppError(INVALID_INPUT, f"知识点太长了，{KNOWLEDGE_POINT_MAX_LEN} 字以内")
        if kp not in items:
            items.append(kp)
    if not items:
        raise AppError(INVALID_INPUT, "请选择要再练的知识点")
    if len(items) > MAX_WEAK_POINTS:
        raise AppError(INVALID_INPUT, f"最多选 {MAX_WEAK_POINTS} 个知识点")
    return items


def _clean_question(q: LLMQuestion) -> Question | None:
    """单题业务校验：不合法返回 None。"""
    if q.type not in ("single", "judge"):
        return None
    stem = (q.stem or "").strip()
    if not (STEM_MIN_LEN <= len(stem) <= STEM_MAX_LEN):
        return None

    expected = KEYS_SINGLE if q.type == "single" else KEYS_JUDGE
    options = [Option(key=(o.key or "").strip().upper(), text=(o.text or "").strip()) for o in (q.options or [])]
    if len(options) != len(expected):
        return None
    if tuple(o.key for o in options) != expected:
        return None
    if q.type == "judge":
        # 判断题固定 A 正确 / B 错误（规范化文本，保证客户端展示一致）
        options = [Option(key="A", text="正确"), Option(key="B", text="错误")]
    texts = [o.text for o in options]
    if any(not t for t in texts):
        return None
    if len(set(texts)) != len(texts):
        return None
    if any(any(p in t for p in FORBIDDEN_PHRASES) for t in texts):
        return None

    answer = (q.answerKey or "").strip().upper()
    if answer not in expected:
        return None
    explanation = (q.explanation or "").strip()
    if not explanation or len(explanation) > EXPLANATION_MAX_LEN:
        return None
    knowledge_point = (q.knowledgePoint or "").strip()
    if not knowledge_point or len(knowledge_point) > KNOWLEDGE_POINT_MAX_LEN:
        return None

    return Question(
        id="",
        index=0,
        type=q.type,
        stem=stem,
        options=options,
        answerKey=answer,
        explanation=explanation,
        knowledgePoint=knowledge_point,
    )


def _shuffle_single(q: Question, rng: random.Random) -> None:
    """Fisher–Yates 洗牌并重映射 answerKey（判断题固定 A 正确 / B 错误，不洗牌）。"""
    if q.type != "single":
        return
    correct = next(o for o in q.options if o.key == q.answerKey)
    texts = [o.text for o in q.options]
    for i in range(len(texts) - 1, 0, -1):
        j = rng.randrange(i + 1)
        texts[i], texts[j] = texts[j], texts[i]
    q.options = [Option(key=KEYS_SINGLE[i], text=texts[i]) for i in range(len(texts))]
    q.answerKey = next(o.key for o in q.options if o.text == correct.text)


def _is_answer_skewed(questions: list[Question]) -> bool:
    if len(questions) < SKEW_MIN_QUESTIONS:
        return False
    counts = Counter(q.answerKey for q in questions)
    top = counts.most_common(1)[0][1]
    return top / len(questions) > SKEW_THRESHOLD


def validate_question_set(
    raw: list[LLMQuestion],
    count: int,
    rng: random.Random | None = None,
) -> list[Question]:
    """按方案 §4.5.4 校验、去重、截断、洗牌；返回有效题目（id/index 已编号）。"""
    rng = rng or random.SystemRandom()
    seen: set[str] = set()
    valid: list[Question] = []
    for raw_q in raw or []:
        q = _clean_question(raw_q)
        if q is None:
            continue
        if q.stem in seen:
            continue
        seen.add(q.stem)
        valid.append(q)
    valid = valid[:count]

    for q in valid:
        _shuffle_single(q, rng)
    if _is_answer_skewed(valid):
        for q in valid:
            _shuffle_single(q, rng)

    for i, q in enumerate(valid):
        q.id = f"q{i + 1}"
        q.index = i
    return valid
