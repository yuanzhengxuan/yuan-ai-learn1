"""POST /quiz/{sessionId}/report 集成测试（MySQL 测试库）。"""

from datetime import UTC, datetime

from app.main import app
from app.schemas.llm import LLMOption, LLMQuestion, QuizLLMOutput, ReportSummary
from app.schemas.session import Session
from tests.helpers import create_stored, get_stored


class FakeRaw:
    usage_metadata = {"input_tokens": 30, "output_tokens": 40, "total_tokens": 70}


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


class QuizRunner:
    def __call__(self, payload):
        return {
            "raw": FakeRaw(),
            "parsed": QuizLLMOutput(questions=[_llm_q(i) for i in range(1, 6)]),
            "parsing_error": None,
        }


class ReportRunner:
    def __init__(self, responses=None):
        self.responses = responses
        self.calls = 0

    def __call__(self, payload):
        self.calls += 1
        if self.responses is not None:
            r = self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]
            if isinstance(r, Exception):
                raise r
            return r
        return {
            "raw": FakeRaw(),
            "parsed": ReportSummary(summary=["要点一：掌握三次握手流程。", "要点二：复习状态迁移。"]),
            "parsing_error": None,
        }


def _setup(client, report_runner=None):
    app.state.quiz_runner = QuizRunner()
    app.state.report_runner = report_runner or ReportRunner()
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    headers = {"Authorization": f"Bearer {token}"}
    start = client.post(
        "/api/v1/quiz/start",
        json={"requestId": "req-1", "topic": "TCP 三次握手", "difficulty": "medium", "count": 5},
        headers=headers,
    ).json()["data"]
    sid = start["sessionId"]
    stored = get_stored(sid)
    return headers, sid, stored


def _answer_all(client, headers, sid, stored, wrong_indices=()):
    for i, q in enumerate(stored.questions):
        key = q.answerKey
        if i in wrong_indices:
            key = next(o.key for o in q.options if o.key != q.answerKey)
        resp = client.post(
            f"/api/v1/quiz/{sid}/answer",
            json={"questionId": q.id, "selectedKey": key, "elapsedMs": 1000},
            headers=headers,
        )
        assert resp.status_code == 200


def test_report_incomplete_returns_409(client):
    headers, sid, stored = _setup(client)
    q0 = stored.questions[0]
    client.post(
        f"/api/v1/quiz/{sid}/answer",
        json={"questionId": q0.id, "selectedKey": q0.answerKey, "elapsedMs": 1000},
        headers=headers,
    )
    resp = client.post(f"/api/v1/quiz/{sid}/report", json={}, headers=headers)
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "INCOMPLETE"


def test_report_ai_summary_and_details(client):
    runner = ReportRunner()
    headers, sid, stored = _setup(client, runner)
    _answer_all(client, headers, sid, stored, wrong_indices=(2,))
    resp = client.post(f"/api/v1/quiz/{sid}/report", json={}, headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["summarySource"] == "ai"
    assert data["summary"] == ["要点一：掌握三次握手流程。", "要点二：复习状态迁移。"]
    assert data["correctCount"] == 4
    assert data["scorePct"] == 80
    assert data["durationMs"] == 5000
    assert data["total"] == 5
    assert data["requestedCount"] == 5
    assert data["source"] == "topic"
    assert data["knowledgePoints"] == []
    assert data["weakPoints"] == [{"knowledgePoint": "知识点3", "wrongCount": 1}]
    assert len(data["details"]) == 5
    wrong_detail = next(d for d in data["details"] if not d["correct"])
    assert wrong_detail["questionId"] == stored.questions[2].id
    assert wrong_detail["selectedKey"] != wrong_detail["correctKey"]
    assert wrong_detail["explanation"]
    assert wrong_detail["elapsedMs"] == 1000
    assert data["disclaimer"] is None
    # 存储状态与幂等
    after = get_stored(sid)
    assert after.status == "reported"
    assert after.report.summarySource == "ai"
    second = client.post(f"/api/v1/quiz/{sid}/report", json={}, headers=headers).json()["data"]
    assert second["generatedAt"] == data["generatedAt"]
    assert runner.calls == 1
    nested = client.get(f"/api/v1/sessions/{sid}", headers=headers).json()["data"]["report"]
    assert nested["sessionId"] == sid
    assert nested["requestedCount"] == 5
    assert nested["source"] == "topic"
    assert nested["knowledgePoints"] == []
    assert nested["summarySource"] == "ai"


def test_report_fallback_when_llm_fails(client):
    bad = {"raw": FakeRaw(), "parsed": None, "parsing_error": ValueError("bad json")}
    runner = ReportRunner([bad, bad])
    headers, sid, stored = _setup(client, runner)
    _answer_all(client, headers, sid, stored, wrong_indices=(1, 3))
    resp = client.post(f"/api/v1/quiz/{sid}/report", json={}, headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["summarySource"] == "fallback"
    assert data["summary"][0].startswith("本次共 5 题，答对 3 题，正确率 60%。")
    assert "知识点2" in data["summary"][1]
    assert data["correctCount"] == 3
    assert data["scorePct"] == 60
    assert len(data["weakPoints"]) == 2
    assert runner.calls == 2


def test_report_summary_filtered_to_5_items(client):
    long_summary = ReportSummary(summary=[f"要点{i}" for i in range(1, 8)])
    runner = ReportRunner([{"raw": FakeRaw(), "parsed": long_summary, "parsing_error": None}])
    headers, sid, stored = _setup(client, runner)
    _answer_all(client, headers, sid, stored)
    data = client.post(f"/api/v1/quiz/{sid}/report", json={}, headers=headers).json()["data"]
    assert data["summarySource"] == "ai"
    assert len(data["summary"]) == 5


def test_report_not_found_and_forbidden(client):
    headers, _, _ = _setup(client)
    assert client.post("/api/v1/quiz/missing/report", json={}, headers=headers).status_code == 404
    other = Session(
        sessionId="s-other3",
        ownerOpenid="someone-else",
        requestId="r-y",
        topic="TCP",
        createdAt=datetime.now(UTC),
        updatedAt=datetime.now(UTC),
    )
    create_stored(other)
    resp = client.post("/api/v1/quiz/s-other3/report", json={}, headers=headers)
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "FORBIDDEN"


def test_report_for_weak_points_exposes_replay_fields(client):
    app.state.quiz_runner = QuizRunner()
    app.state.report_runner = ReportRunner()
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    headers = {"Authorization": f"Bearer {token}"}
    started = client.post(
        "/api/v1/quiz/start",
        json={
            "requestId": "req-weak-replay",
            "source": "weak_points",
            "knowledgePoints": ["学习动机理论", "审计证据"],
            "difficulty": "medium",
            "count": 5,
        },
        headers=headers,
    )
    assert started.status_code == 200
    sid = started.json()["data"]["sessionId"]
    stored = get_stored(sid)
    _answer_all(client, headers, sid, stored)
    resp = client.post(f"/api/v1/quiz/{sid}/report", json={}, headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["requestedCount"] == 5
    assert data["source"] == "weak_points"
    assert data["knowledgePoints"] == ["学习动机理论", "审计证据"]
