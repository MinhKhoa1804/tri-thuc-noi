"""Cấu hình đọc từ biến môi trường (tệp .env). Không ghi bí mật vào mã nguồn."""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]  # thư mục backend/
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'data' / 'app.db'}")
    storage_dir: Path = Path(os.getenv("STORAGE_DIR", str(BASE_DIR / "data" / "files")))
    max_upload_mb: int = int(os.getenv("MAX_UPLOAD_MB", "50"))
    index_dir: Path = Path(os.getenv("INDEX_DIR", str(BASE_DIR / "data" / "index")))
    # Không đặt JWT_SECRET thì sinh ngẫu nhiên: an toàn, nhưng khởi động lại server là phải đăng nhập lại
    jwt_secret: str = os.getenv("JWT_SECRET") or secrets.token_hex(32)
    jwt_expire_minutes: int = int(os.getenv("JWT_EXPIRE_MINUTES", "480"))

    # Trợ lý RAG
    llm_provider: str = os.getenv("LLM_PROVIDER", "ollama")  # ollama | api
    llm_model: str = os.getenv("LLM_MODEL", "qwen2.5:7b-instruct")
    ollama_url: str = os.getenv("OLLAMA_URL", "http://localhost:11434")
    # Thư mục chứa mô hình, tải bằng scripts/setup_embedding.py
    embedding_model: str = os.getenv(
        "EMBEDDING_MODEL", str(BASE_DIR / "data" / "models" / "multilingual-e5-small")
    )
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "800"))  # ký tự
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "150"))
    rag_top_k: int = int(os.getenv("RAG_TOP_K", "5"))
    # Dưới ngưỡng này coi như học liệu không có thông tin.
    # TODO(M-07): chọn lại trên câu hỏi thật; với mô hình E5, câu lạc đề cũng đạt trên 0,75
    rag_min_score: float = float(os.getenv("RAG_MIN_SCORE", "0.35"))

    # OCR
    tesseract_lang: str = os.getenv("TESSERACT_LANG", "vie")
    tesseract_cmd: str = os.getenv("TESSERACT_CMD", "")  # để trống thì tự tìm
    tessdata_dir: Path = Path(os.getenv("TESSDATA_DIR", str(BASE_DIR / "data" / "tessdata")))
    ocr_dpi: int = int(os.getenv("OCR_DPI", "300"))
    # Số trang nhận dạng cùng lúc; chừa một nhân CPU cho máy chủ web
    ocr_workers: int = int(os.getenv("OCR_WORKERS", str(max(1, (os.cpu_count() or 2) - 1))))


settings = Settings()
