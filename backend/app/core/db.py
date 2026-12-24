"""Kết nối cơ sở dữ liệu (SQLAlchemy 2.x). Bảng định nghĩa trong models.py của từng mô-đun."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

_connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=_connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(connection, _record) -> None:
    """SQLite mặc định bỏ qua khoá ngoại; bật lên để giống PostgreSQL khi triển khai."""
    if isinstance(connection, sqlite3.Connection):
        connection.execute("PRAGMA foreign_keys=ON")


class Base(DeclarativeBase):
    """Lớp gốc cho mọi bảng."""


def get_db() -> Iterator[Session]:
    """Dependency của FastAPI: mở một phiên làm việc với CSDL cho mỗi request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
