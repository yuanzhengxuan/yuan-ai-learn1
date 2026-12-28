"""FastAPI 入口：注册路由 / 全局异常处理（统一响应信封）。"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.domain.errors import INTERNAL, AppError

app = FastAPI(title="AI 知识闯关学习小程序 API", version="0.1.0")

API_PREFIX = "/api/v1"


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.http_status,
        content={"ok": False, "error": {"code": exc.code, "message": exc.message, "retryable": exc.retryable}},
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(_: Request, exc: Exception) -> JSONResponse:
    # M0 最小可观测性：不向前端泄漏内部细节
    return JSONResponse(
        status_code=500,
        content={"ok": False, "error": {"code": INTERNAL, "message": "服务开小差了，请稍后再试", "retryable": True}},
    )


@app.get(f"{API_PREFIX}/health")
async def health() -> dict:
    return {"ok": True, "data": {"status": "ok", "version": app.version}}
