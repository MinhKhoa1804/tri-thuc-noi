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
    # Dùng Word, PowerPoint trên máy chủ để dựng trang giống bản gốc; đặt 0 để tắt
    office_preview: bool = os.getenv("OFFICE_PREVIEW", "1") != "0"
    max_upload_mb: int = int(os.getenv("MAX_UPLOAD_MB", "50"))
    index_dir: Path = Path(os.getenv("INDEX_DIR", str(BASE_DIR / "data" / "index")))
    # Nên đặt sang ổ đĩa khác: hỏng ổ thì không mất cả dữ liệu lẫn bản sao lưu
    backup_dir: Path = Path(os.getenv("BACKUP_DIR", str(BASE_DIR / "data" / "backups")))
    # Không đặt JWT_SECRET thì sinh ngẫu nhiên: an toàn, nhưng khởi động lại server là phải đăng nhập lại
    jwt_secret: str = os.getenv("JWT_SECRET") or secrets.token_hex(32)
    jwt_expire_minutes: int = int(os.getenv("JWT_EXPIRE_MINUTES", "480"))

    # Thư mục giao diện đã đóng gói. Để trống khi phát triển (dùng Vite); scripts/chay_may_chu.ps1 tự đặt
    frontend_dir: str = os.getenv("FRONTEND_DIR", "")

    # Trợ lý RAG
    llm_model: str = os.getenv("LLM_MODEL", "qwen2.5:3b")
    ollama_url: str = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
    llm_timeout: int = int(os.getenv("LLM_TIMEOUT", "300"))  # giây; chạy bằng CPU nên có thể lâu
    # Thư mục chứa mô hình, tải bằng scripts/setup_embedding.py
    embedding_model: str = os.getenv(
        "EMBEDDING_MODEL", str(BASE_DIR / "data" / "models" / "multilingual-e5-small")
    )
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "800"))  # ký tự
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "150"))
    rag_top_k: int = int(os.getenv("RAG_TOP_K", "4"))
    # Dưới ngưỡng này coi như học liệu không có thông tin. Chỉ là chốt chặn thô: với mô hình E5,
    # nhiều câu lạc đề vẫn đạt trên 0,8, nên việc từ chối chủ yếu do LLM (xem rag/pipeline.py)
    rag_min_score: float = float(os.getenv("RAG_MIN_SCORE", "0.76"))

    # OCR
    tesseract_lang: str = os.getenv("TESSERACT_LANG", "vie")
    tesseract_cmd: str = os.getenv("TESSERACT_CMD", "")  # để trống thì tự tìm
    tessdata_dir: Path = Path(os.getenv("TESSDATA_DIR", str(BASE_DIR / "data" / "tessdata")))
    ocr_dpi: int = int(os.getenv("OCR_DPI", "300"))
    # Số trang nhận dạng cùng lúc; chừa một nhân CPU cho máy chủ web
    ocr_workers: int = int(os.getenv("OCR_WORKERS", str(max(1, (os.cpu_count() or 2) - 1))))


settings = Settings()
