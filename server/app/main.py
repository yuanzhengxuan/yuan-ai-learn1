"""FastAPI 入口：注册路由 / 全局异常处理（统一响应信封）。"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import auth, quiz, session, share, users, wrong
from app.config import get_settings
from app.db.engine import create_engine
from app.domain.errors import INTERNAL, INVALID_INPUT, AppError
from app.llm.chains import run_quiz_chain, run_report_chain
from app.storage.mysql_store import MySqlStore

API_PREFIX = "/api/v1"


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


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.http_status,
        content={"ok": False, "error": {"code": exc.code, "message": exc.message, "retryable": exc.retryable}},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={"ok": False, "error": {"code": INVALID_INPUT, "message": "请求参数不合法", "retryable": False}},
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


app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(users.router, prefix=API_PREFIX)
app.include_router(quiz.router, prefix=API_PREFIX)
app.include_router(session.router, prefix=API_PREFIX)
app.include_router(share.router, prefix=API_PREFIX)
app.include_router(wrong.router, prefix=API_PREFIX)
