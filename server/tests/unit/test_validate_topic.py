"""domain/validate.py · 主题校验单元测试（TDD）。"""

import pytest

from app.domain.errors import INVALID_INPUT, AppError
from app.domain.validate import MAX_TOPIC_LEN, validate_topic


def test_valid_topic_returns_trimmed():
    assert validate_topic("  TCP 三次握手为什么可靠？  ") == "TCP 三次握手为什么可靠？"


def test_short_ascii_topic_ok():
    assert validate_topic("A1") == "A1"


def test_chinese_with_punctuation_ok():
    assert validate_topic("光合作用！") == "光合作用！"


def test_max_length_ok():
    assert len(validate_topic("a" * MAX_TOPIC_LEN)) == MAX_TOPIC_LEN


@pytest.mark.parametrize("raw", ["", "   ", "!!!!", "？？？……", "——·——", "\n\t"])
def test_empty_or_symbol_only_rejected(raw):
    with pytest.raises(AppError) as exc:
        validate_topic(raw)
    assert exc.value.code == INVALID_INPUT
    assert exc.value.http_status == 400


def test_too_long_rejected():
    with pytest.raises(AppError) as exc:
        validate_topic("a" * (MAX_TOPIC_LEN + 1))
    assert exc.value.code == INVALID_INPUT


def test_none_rejected():
    with pytest.raises(AppError) as exc:
        validate_topic(None)
    assert exc.value.code == INVALID_INPUT
