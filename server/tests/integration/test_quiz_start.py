"""POST /quiz/start 集成测试（TestClient + 注入 fake LLM runner）。"""

import json

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.llm import LLMOption, LLMQuestion, QuizLLMOutput
from app.storage.json_file import JsonFileSessionStore


class FakeRaw:
    def __init__(self, usage=None):
        self.usage_metadata = usage or {
            "input_tokens": 500,
            "output_tokens": 1000,
            "total_tokens": 1500,
        }


def _llm_q(i=1, qtype="single"):
    if qtype == "single":
        opts = [
            LLMOption(key="A", text=f"选项甲{i}"),
            LLMOption(key="B", text=f"选项乙{i}"),
            LLMOption(key="C", text=f"选项丙{i}"),
            LLMOption(key="D", text=f"选项丁{i}"),
        ]
        answer = "A"
    else:
        opts = [LLMOption(key="A", text="正确"), LLMOption(key="B", text="错误")]
        answer = "B"
    return LLMQuestion(
        type=qtype,
        stem=f"第 {i} 道独立完整的题干内容？",
        options=opts,
        answerKey=answer,
        explanation="这是一段合格且不超过两百字的解析内容，说明为什么对以及容易错在哪里。",
        knowledgePoint="测试知识点",
    )


def _ok(n=5):
    qs = [_llm_q(i, "judge" if i == 5 else "single") for i in range(1, n + 1)]
    return {"raw": FakeRaw(), "parsed": QuizLLMOutput(questions=qs), "parsing_error": None}


class FakeRunner:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, payload):
        self.calls.append(payload)
        r = self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]
        if isinstance(r, Exception):
            raise r
        return r


def _client(tmp_path, runner):
    client = TestClient(app)
    client.__enter__()
    app.state.store = JsonFileSessionStore(tmp_path)
    app.state.quiz_runner = runner
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    return client, {"Authorization": f"Bearer {token}"}


def _payload(request_id="req-1", topic="TCP 三次握手为什么可靠？", **kw):
    data = {"requestId": request_id, "topic": topic, "difficulty": "medium", "count": 5}
    data.update(kw)
    return data


def test_start_quiz_success_and_no_answer_leak(tmp_path):
    runner = FakeRunner([_ok()])
    client, headers = _client(tmp_path, runner)
    try:
        resp = client.post("/api/v1/quiz/start", json=_payload(), headers=headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["status"] == "ready"
        assert data["actualCount"] == 5
        assert data["total"] == 5
        assert len(data["questions"]) == 5
        for q in data["questions"]:
            assert "answerKey" not in q
            assert "explanation" not in q
            assert "knowledgePoint" not in q
        # 存储里包含答案
        stored = json.loads((tmp_path / "sessions" / f"{data['sessionId']}.json").read_text(encoding="utf-8"))
        assert stored["questions"][0]["answerKey"]
        # AI 调用日志
        logs = (tmp_path / "ai_logs.jsonl").read_text(encoding="utf-8").strip().splitlines()
        assert len(logs) == 1
        assert json.loads(logs[0])["outcome"] == "ok"
        assert len(runner.calls) == 1
    finally:
        client.__exit__(None, None, None)


def test_partial_valid_questions_continue(tmp_path):
    qs = [_llm_q(1), _llm_q(2), _llm_q(3)]
    bad = _llm_q(4)
    bad.answerKey = "Z"
    result = {"raw": FakeRaw(), "parsed": QuizLLMOutput(questions=[*qs, bad]), "parsing_error": None}
    client, headers = _client(tmp_path, FakeRunner([result]))
    try:
        resp = client.post("/api/v1/quiz/start", json=_payload(), headers=headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["actualCount"] == 3
        assert data["total"] == 5
    finally:
        client.__exit__(None, None, None)


def test_invalid_json_retried_once_then_success(tmp_path):
    runner = FakeRunner(
        [
            {"raw": FakeRaw(), "parsed": None, "parsing_error": ValueError("bad json")},
            _ok(),
        ]
    )
    client, headers = _client(tmp_path, runner)
    try:
        resp = client.post("/api/v1/quiz/start", json=_payload(), headers=headers)
        assert resp.status_code == 200
        assert len(runner.calls) == 2
        logs = [json.loads(x) for x in (tmp_path / "ai_logs.jsonl").read_text(encoding="utf-8").splitlines()]
        assert [log["outcome"] for log in logs] == ["invalid_json", "ok"]
        assert [log["attempt"] for log in logs] == [1, 2]
    finally:
        client.__exit__(None, None, None)


def test_invalid_json_twice_returns_llm_bad_output(tmp_path):
    bad = {"raw": FakeRaw(), "parsed": None, "parsing_error": ValueError("bad json")}
    client, headers = _client(tmp_path, FakeRunner([bad]))
    try:
        resp = client.post("/api/v1/quiz/start", json=_payload(), headers=headers)
        assert resp.status_code == 502
        err = resp.json()["error"]
        assert err["code"] == "LLM_BAD_OUTPUT"
        assert err["retryable"] is True
        session_files = list((tmp_path / "sessions").glob("*.json"))
        stored = json.loads(session_files[0].read_text(encoding="utf-8"))
        assert stored["status"] == "failed"
    finally:
        client.__exit__(None, None, None)


def test_zero_valid_questions_returns_generation_empty(tmp_path):
    empty = {"raw": FakeRaw(), "parsed": QuizLLMOutput(questions=[]), "parsing_error": None}
    client, headers = _client(tmp_path, FakeRunner([empty]))
    try:
        resp = client.post("/api/v1/quiz/start", json=_payload(), headers=headers)
        assert resp.status_code == 502
        assert resp.json()["error"]["code"] == "GENERATION_EMPTY"
    finally:
        client.__exit__(None, None, None)


def test_timeout_returns_llm_timeout_504(tmp_path):
    client, headers = _client(tmp_path, FakeRunner([TimeoutError("upstream timeout")]))
    try:
        resp = client.post("/api/v1/quiz/start", json=_payload(), headers=headers)
        assert resp.status_code == 504
        assert resp.json()["error"]["code"] == "LLM_TIMEOUT"
    finally:
        client.__exit__(None, None, None)


def test_idempotent_same_request_id(tmp_path):
    runner = FakeRunner([_ok()])
    client, headers = _client(tmp_path, runner)
    try:
        first = client.post("/api/v1/quiz/start", json=_payload("req-dup"), headers=headers).json()["data"]
        second = client.post("/api/v1/quiz/start", json=_payload("req-dup"), headers=headers).json()["data"]
        assert first["sessionId"] == second["sessionId"]
        assert len(runner.calls) == 1
    finally:
        client.__exit__(None, None, None)


def test_invalid_topic_and_count_rejected_without_llm(tmp_path):
    runner = FakeRunner([_ok()])
    client, headers = _client(tmp_path, runner)
    try:
        resp = client.post("/api/v1/quiz/start", json=_payload(topic="！！！！"), headers=headers)
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_INPUT"

        resp = client.post("/api/v1/quiz/start", json=_payload(count=7), headers=headers)
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_INPUT"

        req_missing = client.post("/api/v1/quiz/start", json={"topic": "TCP", "count": 5}, headers=headers)
        assert req_missing.status_code == 400

        assert runner.calls == []
    finally:
        client.__exit__(None, None, None)


def test_start_requires_token(tmp_path):
    client, _ = _client(tmp_path, FakeRunner([_ok()]))
    try:
        resp = client.post("/api/v1/quiz/start", json=_payload())
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "UNAUTHORIZED"
    finally:
        client.__exit__(None, None, None)
