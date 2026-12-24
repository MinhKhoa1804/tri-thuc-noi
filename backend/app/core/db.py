"""Kết nối cơ sở dữ liệu (SQLAlchemy 2.x). Bảng định nghĩa trong models.py của từng mô-đun."""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

_connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=_connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Lớp gốc cho mọi bảng."""


def get_db() -> Iterator[Session]:
    """Dependency của FastAPI: mở một phiên làm việc với CSDL cho mỗi request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
