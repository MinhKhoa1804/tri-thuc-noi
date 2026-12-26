"""Tạo bảng CSDL. Import mọi models để SQLAlchemy biết đủ các bảng."""

from __future__ import annotations

from sqlalchemy import Engine

import app.modules.analytics.models  # noqa: F401
import app.modules.auth.models  # noqa: F401
import app.modules.library.models  # noqa: F401
import app.modules.notices.models  # noqa: F401
import app.modules.rag.models  # noqa: F401
import app.modules.study.models  # noqa: F401
from app.core.config import BASE_DIR
from app.core.db import Base


def create_tables(engine: Engine) -> None:
    """Tạo các bảng còn thiếu (không xoá dữ liệu cũ)."""
    (BASE_DIR / "data").mkdir(exist_ok=True)
    Base.metadata.create_all(engine)
