"""Điểm khởi chạy FastAPI. Chạy: uvicorn app.main:app --reload (trong thư mục backend/)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.db import SessionLocal, engine
from app.core.errors import register_error_handlers
from app.core.init_db import create_tables
from app.core.instance_lock import instance_lock
from app.core.web import serve_frontend
from app.modules.analytics.router import router as analytics_router
from app.modules.auth.admin import keep_one_admin
from app.modules.auth.admin import router as admin_router
from app.modules.auth.router import router as auth_router
from app.modules.ingest import jobs
from app.modules.ingest.router import router as ingest_router
from app.modules.library.router import router as library_router
from app.modules.notices.router import router as notices_router
from app.modules.rag.router import router as rag_router
from app.modules.search.router import router as search_router
from app.modules.study import jobs as study_jobs
from app.modules.study.router import router as study_router

@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Khi khởi động: tạo thư mục dữ liệu, các bảng còn thiếu, bật hàng đợi xử lý tệp. Khi tắt: dừng hàng đợi."""
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    settings.index_dir.mkdir(parents=True, exist_ok=True)
    with instance_lock(settings.index_dir):  # không cho phục hồi dữ liệu trong lúc máy chủ chạy
        create_tables(engine)
        with SessionLocal() as db:
            keep_one_admin(db)
        jobs.start()
        study_jobs.start()
        yield
        study_jobs.stop()
        jobs.stop()


app = FastAPI(
    title="Tri Thức Nội — Thư viện học liệu số & Trợ lý hỏi đáp",
    version="0.1.0",
    lifespan=lifespan,
    # Trang mô tả API chỉ dành cho lúc phát triển, không để lộ khi cho người ngoài dùng
    **({"docs_url": None, "redoc_url": None, "openapi_url": None} if settings.frontend_dir else {}),
)

register_error_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # frontend Vite khi phát triển
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (
    auth_router, admin_router, library_router, ingest_router, search_router, rag_router, study_router,
    analytics_router, notices_router,
):  # fmt: skip
    app.include_router(r, prefix="/api")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


if settings.frontend_dir:
    serve_frontend(app, Path(settings.frontend_dir))
