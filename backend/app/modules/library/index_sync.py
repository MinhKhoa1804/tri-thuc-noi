"""Giữ một chỉ mục (từ khoá hoặc vector) khớp với CSDL. Mô-đun search và rag cùng dùng.

CSDL (bảng page_texts) là dữ liệu gốc; chỉ mục chỉ là bản sao để tìm nhanh, mất thì dựng lại được.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.contracts import Page
from app.modules.library.models import PageText
from app.modules.library.permissions import searchable_version_ids


class VersionIndex(Protocol):
    def version_ids(self) -> set[int]: ...
    def remove_version(self, version_id: int) -> None: ...


def sync_index(
    index: VersionIndex,
    sessions: sessionmaker[Session],
    add_pages: Callable[[int, list[Page]], None],
    should_stop: Callable[[], bool] = lambda: False,
) -> bool:
    """So tập phiên bản hai bên: gỡ phần thừa, thêm phần thiếu. Trả về True nếu chỉ mục đã đổi."""
    with sessions() as db:
        wanted = searchable_version_ids(db)
    indexed = index.version_ids()
    for version_id in indexed - wanted:
        index.remove_version(version_id)
    for version_id in sorted(wanted - indexed):
        if should_stop():
            break
        with sessions() as db:
            query = select(PageText).where(PageText.version_id == version_id).order_by(PageText.page_no)
            pages = [Page(r.version_id, r.page_no, r.text, r.from_ocr) for r in db.scalars(query)]
        add_pages(version_id, pages)
    return indexed != wanted
