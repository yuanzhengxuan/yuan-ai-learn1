"""domain/validate.py · 题目校验 / 去重 / 洗牌单元测试（TDD）。"""

import random

from app.domain.validate import validate_question_set
from app.schemas.llm import LLMOption, LLMQuestion


def _q(qtype="single", stem="TCP 三次握手为什么能保证可靠传输？", **kw):
    if qtype == "single":
        default = {
            "options": [
                LLMOption(key="A", text="三次握手能让双方确认收发能力"),
                LLMOption(key="B", text="三次握手是为了给数据加密"),
                LLMOption(key="C", text="三次握手是为了防止服务器宕机"),
                LLMOption(key="D", text="三次握手是为了节省带宽"),
            ],
            "answerKey": "A",
        }
    else:
        default = {
            "options": [LLMOption(key="A", text="正确"), LLMOption(key="B", text="错误")],
            "answerKey": "B",
        }
    default.update(
        {
            "type": qtype,
            "stem": stem,
            "explanation": "三次握手让双方确认收发能力并同步初始序列号，少一次就无法确认对方收到了自己的确认。",
            "knowledgePoint": "三次握手",
        }
    )
    default.update(kw)
    return LLMQuestion(**default)


def test_valid_single_and_judge_kept_and_ids_assigned():
    out = validate_question_set([_q(), _q(qtype="judge", stem="判断题：三次握手需要同步序列号。")], 5)
    assert len(out) == 2
    assert [q.id for q in out] == ["q1", "q2"]
    assert [q.index for q in out] == [0, 1]


def test_invalid_type_dropped():
    assert validate_question_set([_q(type="essay")], 5) == []


def test_single_wrong_option_count_or_keys_dropped():
    bad = _q(options=[LLMOption(key="A", text="甲"), LLMOption(key="B", text="乙")], answerKey="A")
    assert validate_question_set([bad], 5) == []


def test_answer_key_not_in_options_dropped():
    assert validate_question_set([_q(answerKey="Z")], 5) == []


def test_duplicate_option_text_dropped():
    q = _q(
        options=[
            LLMOption(key="A", text="甲乙"),
            LLMOption(key="B", text="甲乙"),
            LLMOption(key="C", text="丙"),
            LLMOption(key="D", text="丁"),
        ],
        answerKey="A",
    )
    assert validate_question_set([q], 5) == []


def test_forbidden_option_phrase_dropped():
    q = _q(
        options=[
            LLMOption(key="A", text="甲"),
            LLMOption(key="B", text="乙"),
            LLMOption(key="C", text="丙"),
            LLMOption(key="D", text="以上都对"),
        ],
        answerKey="A",
    )
    assert validate_question_set([q], 5) == []


def test_explanation_empty_or_too_long_dropped():
    assert validate_question_set([_q(explanation="   ")], 5) == []
    assert validate_question_set([_q(explanation="长" * 201)], 5) == []


def test_knowledge_point_empty_or_too_long_dropped():
    assert validate_question_set([_q(knowledgePoint="")], 5) == []
    assert validate_question_set([_q(knowledgePoint="知" * 13)], 5) == []


def test_duplicate_stem_kept_once():
    out = validate_question_set([_q(), _q(), _q(stem="另一道不同的题干内容？")], 5)
    assert len(out) == 2


def test_truncate_to_count():
    qs = [_q(stem=f"第{i}道独立完整的题干内容？") for i in range(7)]
    out = validate_question_set(qs, 5)
    assert len(out) == 5


def test_shuffle_remaps_answer_key():
    """洗牌后答案 key 必须始终指向原来的正确选项文本。"""
    q = _q()
    correct_text = q.options[0].text
    for seed in range(20):
        out = validate_question_set([q], 5, rng=random.Random(seed))
        got = out[0]
        opt = next(o for o in got.options if o.key == got.answerKey)
        assert opt.text == correct_text
        assert sorted(o.key for o in got.options) == ["A", "B", "C", "D"]


def test_judge_not_shuffled():
    q = _q(qtype="judge")
    out = validate_question_set([q], 5, rng=random.Random(1))
    assert [o.key for o in out[0].options] == ["A", "B"]
    assert out[0].options[0].text == "正确"
    assert out[0].options[1].text == "错误"


def test_judge_options_normalized_to_correct_wrong():
    q = _q(
        qtype="judge",
        options=[LLMOption(key="A", text="对"), LLMOption(key="B", text="错")],
        answerKey="B",
    )
    out = validate_question_set([q], 5)
    assert len(out) == 1
    assert [o.text for o in out[0].options] == ["正确", "错误"]
    assert out[0].answerKey == "B"
