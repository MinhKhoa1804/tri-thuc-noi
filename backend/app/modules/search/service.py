"""Giữ chỉ mục BM25 khớp với CSDL và tìm kiếm theo quyền của người dùng.

Người trình bày: Trần Vũ Hưng.

CSDL (bảng page_texts) là dữ liệu gốc; chỉ mục chỉ là bản sao để tìm nhanh, mất thì dựng lại được.
refresh() so hai bên và sửa phần lệch, nên được gọi sau mọi thay đổi: tệp xử lý xong, tài liệu
bị xoá, máy chủ khởi động lại.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import replace

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.contracts import Page, SearchHit
from app.core.config import settings
from app.modules.auth.models import User
from app.modules.library.index_sync import sync_index
from app.modules.library.models import Document, DocumentVersion
from app.modules.library.permissions import allowed_version_ids
from app.modules.search.bm25 import BM25Index

logger = logging.getLogger(__name__)

_index = BM25Index()


def load() -> None:
    """Đọc chỉ mục từ đĩa khi máy chủ khởi động. Tệp hỏng thì bắt đầu rỗng, refresh() sẽ dựng lại."""
    global _index
    try:
        _index = BM25Index.load(settings.index_dir)
    except ValueError as exc:
        logger.warning("%s; sẽ lập lại chỉ mục", exc)
        _index = BM25Index()


def add_version(version_id: int, pages: list[Page]) -> None:
    """Đưa một phiên bản vào chỉ mục TRƯỚC khi đánh dấu 'ready'.

    Lúc này chưa ai tìm thấy nó (allowed_version_ids chỉ gồm phiên bản ready), còn bản cũ vẫn tìm
    được. Nhờ vậy không có lúc nào tài liệu biến mất khỏi kết quả tìm kiếm.
    """
    # Tên tài liệu có thể được sửa sau này nên không lưu ở đây; search() lấy tên mới nhất từ CSDL
    _index.add_pages(pages, document_title="")
    _index.save(settings.index_dir)


def refresh(sessions: sessionmaker[Session], should_stop: Callable[[], bool] = lambda: False) -> None:
    """Gỡ phiên bản không còn dùng, thêm phiên bản còn thiếu. Không có gì lệch thì gần như tức thì.

    Lỗi chỉ ghi nhật ký: chỉ mục lệch tạm thời không được làm hỏng việc xử lý tệp, và lần gọi
    sau sẽ tự sửa. Kết quả tìm kiếm vẫn đúng quyền vì search() luôn lọc theo CSDL.
    """
    try:
        changed = sync_index(
            _index, sessions, lambda _, pages: _index.add_pages(pages, ""), should_stop
        )
        if changed:
            _index.save(settings.index_dir)
    except Exception:
        logger.exception("Không cập nhật được chỉ mục tìm kiếm")


def top_pages(query: str, k: int, allowed_versions: set[int]) -> list[tuple[int, int]]:
    """Các trang (version_id, page_no) khớp từ khoá nhất, cho mô-đun rag trộn với kết quả vector."""
    return [(hit.version_id, hit.page_no) for hit in _index.search(query, k, allowed_versions)]


def coverage(words: set[str], texts: list[str]) -> float:
    """Xem BM25Index.coverage. Mô-đun rag dùng để biết đoạn văn có nói đúng điều được hỏi không."""
    return _index.coverage(words, texts)


def search(
    db: Session, user: User, query: str, course_id: int | None = None, k: int = 10
) -> list[SearchHit]:
    """Tìm trong những tài liệu người dùng được xem, có thể giới hạn trong một học phần."""
    allowed = allowed_version_ids(db, user, course_id)
    hits = _index.search(query, k, allowed)
    titles = dict(
        db.execute(
            select(DocumentVersion.id, Document.title)
            .join(Document, Document.id == DocumentVersion.document_id)
            .where(DocumentVersion.id.in_({hit.version_id for hit in hits}))
        ).all()
    )
    return [replace(h, document_title=titles[h.version_id]) for h in hits if h.version_id in titles]
