"""S6 薄弱点再练集成测试：source=weak_points 校验 / 主题 / 提示词 payload / 额度。"""

from app.config import get_settings
from app.main import app
from app.schemas.llm import LLMOption, LLMQuestion, QuizLLMOutput
from tests.helpers import get_stored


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
        knowledgePoint="学习动机理论",
    )


class FakeRunner:
    def __init__(self):
        self.calls = []

    def __call__(self, payload):
        self.calls.append(payload)
        return {
            "raw": FakeRaw(),
            "parsed": QuizLLMOutput(questions=[_llm_q(i) for i in range(1, 6)]),
            "parsing_error": None,
        }


def _login(client, runner):
    app.state.quiz_runner = runner
    token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}


def test_retrain_weak_points_success(client):
    runner = FakeRunner()
    headers = _login(client, runner)
    resp = client.post(
        "/api/v1/quiz/start",
        json={
            "requestId": "req-retrain-1",
            "source": "weak_points",
            "knowledgePoints": ["学习动机理论", "审计证据"],
            "difficulty": "medium",
            "count": 5,
        },
        headers=headers,
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["status"] == "ready"
    assert data["actualCount"] == 5
    assert data["quota"]["used"] == 1
    sid = data["sessionId"]
    stored = get_stored(sid)
    assert stored.topic == "薄弱点再练：学习动机理论、审计证据"
    assert stored.source == "weak_points"
    assert stored.knowledgePoints == ["学习动机理论", "审计证据"]
    assert len(runner.calls) == 1
    payload = runner.calls[0]
    assert payload["knowledgePoints"] == ["学习动机理论", "审计证据"]
    assert "学习动机理论" in payload["weak_instruction"]


def test_retrain_invalid_params_rejected_without_llm(client):
    runner = FakeRunner()
    headers = _login(client, runner)
    bad_payloads = [
        {"requestId": "r-bad-1", "source": "weak_points", "knowledgePoints": []},
        {"requestId": "r-bad-2", "source": "weak_points", "knowledgePoints": ["A点", "B点", "C点", "D点"]},
        {"requestId": "r-bad-3", "source": "weak_points", "knowledgePoints": ["  "]},
        {"requestId": "r-bad-4", "source": "weak_points", "knowledgePoints": ["这是一个超过十二个字的知识点名称啊"]},
    ]
    for body in bad_payloads:
        resp = client.post("/api/v1/quiz/start", json=body, headers=headers)
        assert resp.status_code == 400, body
        assert resp.json()["error"]["code"] == "INVALID_INPUT"
    assert runner.calls == []


def test_topic_mode_still_requires_topic(client):
    runner = FakeRunner()
    headers = _login(client, runner)
    resp = client.post(
        "/api/v1/quiz/start",
        json={"requestId": "r-no-topic", "count": 5},
        headers=headers,
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "INVALID_INPUT"


def test_retrain_counts_toward_daily_quota(client):
    runner = FakeRunner()
    headers = _login(client, runner)
    for i in range(1, 4):
        resp = client.post(
            "/api/v1/quiz/start",
            json={
                "requestId": f"req-retrain-q-{i}",
                "source": "weak_points",
                "knowledgePoints": ["学习动机理论"],
                "count": 5,
            },
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["quota"]["remaining"] == 3 - i
    resp = client.post(
        "/api/v1/quiz/start",
        json={
            "requestId": "req-retrain-q-4",
            "source": "weak_points",
            "knowledgePoints": ["学习动机理论"],
            "count": 5,
        },
        headers=headers,
    )
    assert resp.status_code == 429
    assert resp.json()["error"]["code"] == "QUOTA_EXCEEDED"
    assert len(runner.calls) == 3
    assert get_settings().DAILY_GROUP_LIMIT == 3
