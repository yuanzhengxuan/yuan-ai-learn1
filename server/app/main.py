"""FastAPI 入口：注册路由 / 全局异常处理 / 请求日志中间件（统一响应信封）。"""

import json
import logging
import re
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.routes import auth, quiz, session, share, users, wrong
from app.config import get_settings
from app.db.engine import create_engine
from app.domain.errors import (
    FORBIDDEN,
    INCOMPLETE,
    INTERNAL,
    INVALID_INPUT,
    NOT_FOUND,
    RATE_LIMITED,
    UNAUTHORIZED,
    AppError,
)
from app.llm.chains import run_quiz_chain, run_report_chain
from app.storage.mysql_store import MySqlStore

API_PREFIX = "/api/v1"
AVATAR_FILENAME_RE = re.compile(r"^[0-9a-f]{32}\.(?:png|jpg|gif|webp)$")

request_logger = logging.getLogger("app.request")
error_logger = logging.getLogger("app.error")


def _rid(request: Request) -> str:
    return getattr(request.state, "request_id", "")


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = create_engine()
    app.state.engine = engine
    app.state.store = MySqlStore(engine)
    app.state.quiz_runner = run_quiz_chain
    app.state.report_runner = run_report_chain
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(title="AI 知识闯关学习小程序 API", version="0.1.0", lifespan=lifespan)

if get_settings().ENV == "dev":
    # 仅方便 H5 浏览器联调（微信小程序不走 CORS）
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    """最小可观测性（方案 §4.4.0 / §4.10）：每个请求一行 JSON 日志 + X-Request-Id 透传。"""
    rid = request.headers.get("x-request-id") or uuid.uuid4().hex
    request.state.request_id = rid
    started = time.monotonic()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-Id"] = rid
    finally:
        request_logger.info(
            json.dumps(
                {
                    "requestId": rid,
                    "method": request.method,
                    "path": request.url.path,
                    "status": status,
                    "latencyMs": int((time.monotonic() - started) * 1000),
                },
                ensure_ascii=False,
            )
        )
    return response


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.http_status,
        content={
            "ok": False,
            "error": {
                "code": exc.code,
                "message": exc.message,
                "retryable": exc.retryable,
                "requestId": _rid(request),
            },
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={
            "ok": False,
            "error": {
                "code": INVALID_INPUT,
                "message": "请求参数不合法",
                "retryable": False,
                "requestId": _rid(request),
            },
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    status = exc.status_code
    if status >= 500:
        code, message, retryable = INTERNAL, "服务开小差了，请稍后再试", True
    else:
        codes = {
            400: INVALID_INPUT,
            401: UNAUTHORIZED,
            403: FORBIDDEN,
            404: NOT_FOUND,
            405: INVALID_INPUT,
            409: INCOMPLETE,
            429: RATE_LIMITED,
        }
        messages = {
            401: "请先登录",
            403: "无权访问",
            404: "接口不存在",
            405: "请求方法不允许",
            409: "当前状态不允许该操作",
            429: "请求过于频繁，请稍后再试",
        }
        code, message, retryable = codes.get(status, INVALID_INPUT), messages.get(status, "请求不合法"), False
    return JSONResponse(
        status_code=status,
        content={
            "ok": False,
            "error": {
                "code": code,
                "message": message,
                "retryable": retryable,
                "requestId": _rid(request),
            },
        },
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    # M0 最小可观测性：不向前端泄漏内部细节；错误信封带 requestId 便于对日志排查
    error_logger.error(
        "unhandled error",
        extra={"requestId": _rid(request), "path": request.url.path, "errorType": type(exc).__name__},
        exc_info=exc,
    )
    return JSONResponse(
        status_code=500,
        content={
            "ok": False,
            "error": {
                "code": INTERNAL,
                "message": "服务开小差了，请稍后再试",
                "retryable": True,
                "requestId": _rid(request),
            },
        },
    )


@app.get(f"{API_PREFIX}/health")
async def health() -> dict:
    return {"ok": True, "data": {"status": "ok", "version": app.version}}


@app.get("/uploads/avatars/{filename}", include_in_schema=False)
async def serve_avatar(filename: str) -> FileResponse:
    if not AVATAR_FILENAME_RE.fullmatch(filename):
        raise AppError(NOT_FOUND, "头像不存在", http_status=404)
    path = Path(get_settings().AVATAR_DIR) / filename
    if not path.is_file():
        raise AppError(NOT_FOUND, "头像不存在", http_status=404)
    return FileResponse(path)


app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(users.router, prefix=API_PREFIX)
app.include_router(quiz.router, prefix=API_PREFIX)
app.include_router(session.router, prefix=API_PREFIX)
app.include_router(share.router, prefix=API_PREFIX)
app.include_router(wrong.router, prefix=API_PREFIX)
