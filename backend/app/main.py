"""FastAPI 入口。启动：cd backend && uvicorn app.main:app --reload --port 8000

OJ_html 版：除 API 外，还用 StaticFiles 托管项目根目录的前端（index.html），
访问 http://localhost:8000 即打开测评系统首页。
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api.v1 import auth, judge, problems, run, submissions
from .core.config import FAKE_JUDGE
from .core.errors import ApiError, api_error_handler
from .db import init_db

app = FastAPI(title="OJ Web API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(ApiError, api_error_handler)

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(problems.router, prefix="/api/v1", tags=["problems"])
app.include_router(submissions.router, prefix="/api/v1", tags=["submissions"])
app.include_router(judge.router, prefix="/api/v1", tags=["judge"])
app.include_router(run.router, prefix="/api/v1", tags=["run"])


@app.get("/api/v1/health", tags=["meta"])
def health():
    return {"code": 0, "message": "ok", "data": {"status": "up", "fake_judge": FAKE_JUDGE}}


# 前端静态资源（必须最后注册：APIRouter 与 health 等显式路由优先匹配，其余落到前端文件）
FRONTEND_DIR = Path(__file__).resolve().parents[2]  # OJ_html 项目根
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")


@app.on_event("startup")
def on_startup():
    init_db()
    if FAKE_JUDGE:
        from .services import fake_judge

        fake_judge.start()
