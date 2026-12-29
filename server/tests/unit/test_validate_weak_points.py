"""domain/validate 薄弱点再练参数校验单元测试。"""

import pytest

from app.domain.errors import INVALID_INPUT, AppError
from app.domain.validate import validate_knowledge_points


def test_valid_trims_and_dedupes():
    assert validate_knowledge_points([" 学习动机理论 ", "审计证据", "学习动机理论"]) == [
        "学习动机理论",
        "审计证据",
    ]


def test_empty_or_whitespace_rejected():
    for raw in ([], ["  ", ""]):
        with pytest.raises(AppError) as exc:
            validate_knowledge_points(raw)
        assert exc.value.code == INVALID_INPUT


def test_more_than_three_rejected():
    with pytest.raises(AppError) as exc:
        validate_knowledge_points(["A点", "B点", "C点", "D点"])
    assert exc.value.code == INVALID_INPUT


def test_too_long_rejected():
    with pytest.raises(AppError) as exc:
        validate_knowledge_points(["这是一个超过十二个字的知识点名称啊"])
    assert exc.value.code == INVALID_INPUT
