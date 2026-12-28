"""POST /quiz/{sessionId}/answer 集成测试。"""

import json

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.llm import LLMOption, LLMQuestion, QuizLLMOutput
from app.storage.json_file import JsonFileSessionStore


class FakeRaw:
    usage_metadata = {"input_tokens": 10, "output_tokens": 20, "total_tokens": 30}


def _llm_q(i):
    return LLMQuestion(
        type="single",
        stem=f"第 {i} 道独立完整的题干内容？",
        options=[
            LLMOption(key="A", text=f"选项甲{i}"),
            LLMOption(key="B", text=f"选项乙{i}"),
            LLMOption(key="C", text=f"选项丙{i}"),
            LLMOption(key="D", text=f"选项丁{i}"),
        ],
        answerKey="A",
        explanation="这是一段合格且不超过两百字的解析内容，说明为什么对以及容易错在哪里。",
        knowledgePoint=f"知识点{i}",
    )


class FakeRunner:
    def __init__(self):
        self.calls = 0

    def __call__(self, payload):
        self.calls += 1
        return {
            "raw": FakeRaw(),
            "parsed": QuizLLMOutput(questions=[_llm_q(i) for i in range(1, 6)]),
            "parsing_error": None,
        }


def _setup(tmp_path):
    client = TestClient(app)
    client.__enter__()
    app.state.store = JsonFileSessionStore(tmp_path)
    app.state.quiz_runner = FakeRunner()
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    headers = {"Authorization": f"Bearer {token}"}
    start = client.post(
        "/api/v1/quiz/start",
        json={"requestId": "req-1", "topic": "TCP 三次握手", "difficulty": "medium", "count": 5},
        headers=headers,
    ).json()["data"]
    return client, headers, start


def _answer(client, headers, sid, qid, key="A", elapsed=1000):
    return client.post(
        f"/api/v1/quiz/{sid}/answer",
        json={"questionId": qid, "selectedKey": key, "elapsedMs": elapsed},
        headers=headers,
    )


def test_answer_correct_returns_verdict_and_explanation(tmp_path):
    client, headers, start = _setup(tmp_path)
    try:
        sid = start["sessionId"]
        # 找到正确答案对应的 key（洗牌后题目顺序变了，用服务端存储确认）
        stored = json.loads((tmp_path / "sessions" / f"{sid}.json").read_text(encoding="utf-8"))
        q0 = stored["questions"][0]
        resp = _answer(client, headers, sid, q0["id"], q0["answerKey"])
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["questionId"] == q0["id"]
        assert data["correct"] is True
        assert data["correctKey"] == q0["answerKey"]
        assert data["explanation"]
        assert data["knowledgePoint"]
        assert data["answeredCount"] == 1
        assert data["total"] == 5
        assert data["isLast"] is False
    finally:
        client.__exit__(None, None, None)


def test_answer_wrong_returns_correct_key(tmp_path):
    client, headers, start = _setup(tmp_path)
    try:
        sid = start["sessionId"]
        stored = json.loads((tmp_path / "sessions" / f"{sid}.json").read_text(encoding="utf-8"))
        q0 = stored["questions"][0]
        wrong_key = next(o["key"] for o in q0["options"] if o["key"] != q0["answerKey"])
        data = _answer(client, headers, sid, q0["id"], wrong_key).json()["data"]
        assert data["correct"] is False
        assert data["correctKey"] == q0["answerKey"]
        assert data["explanation"]
    finally:
        client.__exit__(None, None, None)


def test_answer_idempotent_same_question(tmp_path):
    client, headers, start = _setup(tmp_path)
    try:
        sid = start["sessionId"]
        stored = json.loads((tmp_path / "sessions" / f"{sid}.json").read_text(encoding="utf-8"))
        q0 = stored["questions"][0]
        first = _answer(client, headers, sid, q0["id"], q0["answerKey"]).json()["data"]
        wrong_key = next(o["key"] for o in q0["options"] if o["key"] != q0["answerKey"])
        second = _answer(client, headers, sid, q0["id"], wrong_key).json()["data"]
        assert second["correct"] is True  # 原判定，不重写
        assert second["correctKey"] == first["correctKey"]
        after = json.loads((tmp_path / "sessions" / f"{sid}.json").read_text(encoding="utf-8"))
        assert len(after["answers"]) == 1
    finally:
        client.__exit__(None, None, None)


def test_answer_invalid_option_and_unknown_question(tmp_path):
    client, headers, start = _setup(tmp_path)
    try:
        sid = start["sessionId"]
        stored = json.loads((tmp_path / "sessions" / f"{sid}.json").read_text(encoding="utf-8"))
        q0 = stored["questions"][0]
        resp = _answer(client, headers, sid, q0["id"], "Z")
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_INPUT"

        resp = _answer(client, headers, sid, "nope", "A")
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_INPUT"
    finally:
        client.__exit__(None, None, None)


def test_answer_all_marks_completed_and_duration(tmp_path):
    client, headers, start = _setup(tmp_path)
    try:
        sid = start["sessionId"]
        stored = json.loads((tmp_path / "sessions" / f"{sid}.json").read_text(encoding="utf-8"))
        qs = stored["questions"]
        for i, q in enumerate(qs):
            resp = _answer(client, headers, sid, q["id"], q["options"][0]["key"], 1000 * (i + 1))
            assert resp.status_code == 200
        last = resp.json()["data"]
        assert last["isLast"] is True
        assert last["answeredCount"] == 5
        after = json.loads((tmp_path / "sessions" / f"{sid}.json").read_text(encoding="utf-8"))
        assert after["status"] == "completed"
        assert after["durationMs"] == 15000
    finally:
        client.__exit__(None, None, None)


def test_answer_elapsed_clamped(tmp_path):
    client, headers, start = _setup(tmp_path)
    try:
        sid = start["sessionId"]
        stored = json.loads((tmp_path / "sessions" / f"{sid}.json").read_text(encoding="utf-8"))
        q0 = stored["questions"][0]
        _answer(client, headers, sid, q0["id"], q0["answerKey"], 999999)
        after = json.loads((tmp_path / "sessions" / f"{sid}.json").read_text(encoding="utf-8"))
        assert after["answers"][0]["elapsedMs"] == 600000
    finally:
        client.__exit__(None, None, None)


def test_answer_not_found_and_forbidden(tmp_path):
    client, headers, start = _setup(tmp_path)
    try:
        assert _answer(client, headers, "missing", "q1", "A").status_code == 404
        # 另一个 openid 的 token
        other = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
        # 用另一个 openid 直接造会话
        from datetime import UTC, datetime

        from app.schemas.session import Session

        s = Session(
            sessionId="s-other2",
            ownerOpenid="someone-else",
            requestId="r-x",
            topic="TCP",
            createdAt=datetime.now(UTC),
            updatedAt=datetime.now(UTC),
        )
        import asyncio

        asyncio.run(app.state.store.create(s))
        resp = _answer(client, {"Authorization": f"Bearer {other}"}, "s-other2", "q1", "A")
        assert resp.status_code == 403
        assert resp.json()["error"]["code"] == "FORBIDDEN"
    finally:
        client.__exit__(None, None, None)
