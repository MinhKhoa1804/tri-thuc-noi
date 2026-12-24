"""Điểm khởi chạy FastAPI. Chạy: uvicorn app.main:app --reload (trong thư mục backend/)."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.modules.analytics.router import router as analytics_router
from app.modules.auth.router import router as auth_router
from app.modules.ingest.router import router as ingest_router
from app.modules.library.router import router as library_router
from app.modules.rag.router import router as rag_router
from app.modules.search.router import router as search_router

app = FastAPI(title="Tri Thức Nội — Thư viện học liệu số & Trợ lý hỏi đáp", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # frontend Vite khi phát triển
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth_router, library_router, ingest_router, search_router, rag_router, analytics_router):
    app.include_router(r, prefix="/api")


@app.on_event("startup")
def _prepare_dirs() -> None:
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    settings.index_dir.mkdir(parents=True, exist_ok=True)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
