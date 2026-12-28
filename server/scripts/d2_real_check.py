"""D2 真实验收：10 次真实出题（真实 DeepSeek），验证成功率 / P90 / 答案不泄漏。

用法（在 server 目录）：
    .venv\\Scripts\\python.exe scripts\\d2_real_check.py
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
    out = Path(__file__).resolve().parent.parent / "tests" / "prompt_eval" / "d2_real_check.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    runs = []
    with TestClient(app) as client:
        token = client.post("/api/v1/auth/wx-login", json={"code": "dev-code"}).json()["data"]["token"]
        headers = {"Authorization": f"Bearer {token}"}
        for i in range(1, 11):
            t0 = time.monotonic()
            resp = client.post(
                "/api/v1/quiz/start",
                json={"requestId": f"d2-real-{i}-{time.time_ns()}", "topic": "TCP 三次握手为什么可靠？", "difficulty": "medium", "count": 5},
                headers=headers,
            )
            ms = int((time.monotonic() - t0) * 1000)
            body = resp.json()
            ok = resp.status_code == 200 and body.get("ok") and body["data"]["actualCount"] >= 1
            leaked = False
            if ok:
                for q in body["data"]["questions"]:
                    if any(k in q for k in ("answerKey", "explanation", "knowledgePoint")):
                        leaked = True
            runs.append({"run": i, "status": resp.status_code, "ok": ok, "latencyMs": ms, "actualCount": body.get("data", {}).get("actualCount", 0), "leaked": leaked})
            print(f"run {i}: ok={ok} {ms}ms actualCount={runs[-1]['actualCount']} leaked={leaked}")
    oks = [r for r in runs if r["ok"]]
    lat = sorted(r["latencyMs"] for r in runs)
    p90 = lat[max(0, int(len(lat) * 0.9) - 1)]
    summary = {
        "generatedAt": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "success": len(oks),
        "total": len(runs),
        "p90LatencyMs": p90,
        "maxLatencyMs": max(lat),
        "anyLeak": any(r["leaked"] for r in runs),
        "runs": runs,
    }
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SUMMARY: {len(oks)}/{len(runs)} success, p90={p90}ms, leak={summary['anyLeak']}")
    passed = len(oks) >= 9 and p90 <= 20000 and not summary["anyLeak"]
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
