"""S0-B / S0-C 探针：LangChain ChatDeepSeek + with_structured_output(json_mode) 稳定性与耗时。

用法（在 server 目录）：
    .venv\\Scripts\\python.exe scripts\\s0_probe.py
结果写入 tests/prompt_eval/s0_probe_result.json
"""

import json
import statistics
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

# 允许从 server/ 目录直接运行
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langchain_core.prompts import ChatPromptTemplate  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.llm.client import LLM_MAX_TOKENS_GENERATE, create_chat_model  # noqa: E402
from app.llm.prompts import QUIZ_HUMAN_PROMPT, QUIZ_PROMPT_VERSION, QUIZ_SYSTEM_PROMPT  # noqa: E402
from app.schemas.llm import QuizLLMOutput  # noqa: E402

TOPICS = [
    "TCP 三次握手为什么可靠？",
    "光合作用",
    "唐朝诗人李白",
]
ATTEMPTS_PER_TOPIC = 2


def main() -> int:
    s = get_settings()
    if not s.DEEPSEEK_API_KEY:
        print("缺少 DEEPSEEK_API_KEY，请先在 server/.env 配置")
        return 1

    prompt = ChatPromptTemplate.from_messages(
        [("system", QUIZ_SYSTEM_PROMPT), ("human", QUIZ_HUMAN_PROMPT)]
    )
    model = create_chat_model(max_tokens=LLM_MAX_TOKENS_GENERATE)
    structured = model.with_structured_output(QuizLLMOutput, method="json_mode", include_raw=True)
    chain = prompt | structured

    runs = []
    for topic in TOPICS:
        for attempt in range(1, ATTEMPTS_PER_TOPIC + 1):
            t0 = time.perf_counter()
            try:
                result = chain.invoke({"topic": topic, "count": 5, "difficulty": "中等"})
                latency_ms = int((time.perf_counter() - t0) * 1000)
                parsed = result.get("parsed")
                raw = result.get("raw")
                parsing_error = result.get("parsing_error")
                usage = getattr(raw, "usage_metadata", None) or {}
                count = len(parsed.questions) if parsed is not None else 0
                ok = parsed is not None and parsing_error is None and count > 0
                runs.append(
                    {
                        "topic": topic,
                        "attempt": attempt,
                        "latencyMs": latency_ms,
                        "ok": ok,
                        "questionCount": count,
                        "usage": usage,
                        "error": str(parsing_error) if parsing_error else None,
                    }
                )
                print(f"[{'OK' if ok else 'FAIL'}] {topic} #{attempt}: {latency_ms}ms, questions={count}")
            except Exception as exc:  # noqa: BLE001
                latency_ms = int((time.perf_counter() - t0) * 1000)
                runs.append(
                    {
                        "topic": topic,
                        "attempt": attempt,
                        "latencyMs": latency_ms,
                        "ok": False,
                        "questionCount": 0,
                        "usage": {},
                        "error": f"{type(exc).__name__}: {exc}",
                    }
                )
                print(f"[ERROR] {topic} #{attempt}: {latency_ms}ms, {type(exc).__name__}: {exc}")

    ok_runs = [r for r in runs if r["ok"]]
    latencies = sorted(r["latencyMs"] for r in runs)
    p90 = latencies[max(0, int(len(latencies) * 0.9) - 1)] if latencies else 0
    summary = {
        "generatedAt": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model": s.LLM_MODEL,
        "promptVersion": QUIZ_PROMPT_VERSION,
        "totalRuns": len(runs),
        "okRuns": len(ok_runs),
        "p90LatencyMs": p90,
        "maxLatencyMs": max(latencies) if latencies else 0,
        "medianLatencyMs": int(statistics.median(latencies)) if latencies else 0,
        "runs": runs,
    }
    out = Path(__file__).resolve().parent.parent / "tests" / "prompt_eval" / "s0_probe_result.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"\nSUMMARY: {len(ok_runs)}/{len(runs)} ok, "
        f"p90={p90}ms, max={summary['maxLatencyMs']}ms -> {out}"
    )
    return 0 if len(ok_runs) == len(runs) else 1


if __name__ == "__main__":
    raise SystemExit(main())
