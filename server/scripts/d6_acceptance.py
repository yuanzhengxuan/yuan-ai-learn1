"""D6 验收：连续 3 次完整流程（真实 DeepSeek）：登录 → 出题 → 答完 → 报告。

用法（在 server 目录）：
    .venv\\Scripts\\python.exe scripts\\d6_acceptance.py
"""

import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def main() -> int:
    out = Path(__file__).resolve().parent.parent / "tests" / "prompt_eval" / "d6_acceptance.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    flows = []
    with TestClient(app) as client:
        token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
        headers = {"Authorization": f"Bearer {token}"}
        for i in range(1, 4):
            t0 = time.monotonic()
            ok = True
            detail = {}
            try:
                start_resp = client.post(
                    "/api/v1/quiz/start",
                    json={
                        "requestId": f"d6-flow-{i}-{time.time_ns()}",
                        "topic": "TCP 三次握手为什么可靠？",
                        "difficulty": "medium",
                        "count": 5,
                    },
                    headers=headers,
                )
                start = start_resp.json()["data"]
                sid = start["sessionId"]
                total = start["actualCount"]
                correct = 0
                for q in start["questions"]:
                    ans = client.post(
                        f"/api/v1/quiz/{sid}/answer",
                        json={"questionId": q["id"], "selectedKey": q["options"][0]["key"], "elapsedMs": 1500},
                        headers=headers,
                    )
                    if ans.status_code == 200 and ans.json()["data"]["correct"]:
                        correct += 1
                rep_resp = client.post(f"/api/v1/quiz/{sid}/report", json={}, headers=headers)
                rep = rep_resp.json()["data"]
                ok = (
                    start_resp.status_code == 200
                    and rep_resp.status_code == 200
                    and rep["total"] == total
                    and rep["correctCount"] == correct
                    and 1 <= len(rep["summary"]) <= 5
                    and rep["summarySource"] in ("ai", "fallback")
                    and len(rep["details"]) == total
                )
                detail = {
                    "total": total,
                    "correctCount": rep["correctCount"],
                    "scorePct": rep["scorePct"],
                    "summarySource": rep["summarySource"],
                    "summaryCount": len(rep["summary"]),
                    "weakPoints": len(rep["weakPoints"]),
                }
            except Exception as exc:  # noqa: BLE001
                ok = False
                detail = {"error": f"{type(exc).__name__}: {exc}"}
            ms = int((time.monotonic() - t0) * 1000)
            flows.append({"flow": i, "ok": ok, "latencyMs": ms, **detail})
            print(f"flow {i}: ok={ok} {ms}ms {detail}")
    summary = {
        "generatedAt": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "success": sum(1 for f in flows if f["ok"]),
        "total": len(flows),
        "flows": flows,
    }
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SUMMARY: {summary['success']}/{summary['total']} flows ok")
    return 0 if summary["success"] == summary["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
