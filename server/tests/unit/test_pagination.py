"""domain/pagination 单元测试：学习记录游标编码 / 解码。"""

from datetime import UTC, datetime

import pytest

from app.domain.pagination import decode_cursor, encode_cursor


def test_cursor_roundtrip_keeps_microseconds():
    ts = datetime(2026, 12, 29, 8, 30, 15, 123456, tzinfo=UTC)
    cursor = encode_cursor(ts, 42)
    micros, row_id = decode_cursor(cursor)
    assert row_id == 42
    assert datetime.fromtimestamp(micros / 1_000_000, tz=UTC) == ts


def test_cursor_invalid_raises_value_error():
    with pytest.raises(ValueError):
        decode_cursor("not-a-cursor!!")
    with pytest.raises(ValueError):
        decode_cursor("abc")
