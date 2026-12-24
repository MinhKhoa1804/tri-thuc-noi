"""Ghi nhật ký truy cập, nguồn số liệu cho trang Thống kê. Người trình bày: Khoa."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.analytics.models import AccessLog
from app.modules.auth.models import User


def log_access(
    db: Session, user: User, action: str, document_id: int | None = None, query: str | None = None
) -> None:
    """action: view | download | search | ask."""
    db.add(
        AccessLog(
            user_id=user.id, action=action, document_id=document_id, query=query[:512] if query else None
        )
    )
    db.commit()
