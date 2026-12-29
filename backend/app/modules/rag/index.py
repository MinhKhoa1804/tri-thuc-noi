"""Kho vector của toàn thư viện: cập nhật khi học liệu thay đổi, và truy hồi đoạn liên quan.

Người trình bày: Nguyễn Đức Anh.

Cách giữ khớp với CSDL giống mô-đun search (xem library/index_sync.py). Khác một điểm: máy chưa có
mô hình nhúng thì tệp vẫn xử lý xong và tìm từ khoá vẫn chạy, chỉ trợ lý là chưa dùng được.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from pathlib import Path

import numpy as np
from sqlalchemy.orm import Session, sessionmaker

from app.contracts import Chunk, Page
from app.core.config import settings
from app.modules.ingest.extract import Cancelled
from app.modules.library.index_sync import sync_index
from app.modules.rag.chunking import chunk_pages
from app.modules.rag.embedding import Embedder, EmbeddingUnavailable
from app.modules.rag.vector_store import VectorStore

logger = logging.getLogger(__name__)

_BATCH = 32  # nhúng từng lô để dừng được giữa chừng khi máy chủ tắt

_embedder = Embedder(settings.embedding_model)
_store = VectorStore()


def warm_up() -> None:
    """Nạp sẵn mô hình khi máy chủ khởi động, để người hỏi đầu tiên không phải chờ."""
    try:
        _embedder.encode_query("khởi động")
    except EmbeddingUnavailable as exc:
        logger.warning("%s", exc)
    except Exception:
        logger.exception("Không nạp được mô hình nhúng")


def _signature() -> str:
    """Mô hình và cách chia đoạn đã dùng. Chỉ lấy tên mô hình, vì đường dẫn khác nhau giữa các máy."""
    return f"{Path(settings.embedding_model).name}|{settings.chunk_size}|{settings.chunk_overlap}"


def load() -> None:
    """Đọc kho vector từ đĩa. Tệp hỏng, hoặc đã đổi mô hình hay cỡ chunk, thì bắt đầu rỗng."""
    global _store
    try:
        _store = VectorStore.load(settings.index_dir)
    except ValueError as exc:
        logger.warning("%s; sẽ nhúng lại", exc)
        _store = VectorStore()
    # Kho ghi trước đây có cả đường dẫn ("D:\\...\\multilingual-e5-small|800|150"): bỏ phần đường dẫn rồi mới so, để
    # chuyển dự án sang thư mục hay máy khác không phải nhúng lại cả thư viện
    if re.split(r"[\\/]", _store.signature)[-1] == _signature():
        _store.signature = _signature()
    else:
        _store = VectorStore(_signature())


def _embed(pages: list[Page], should_stop: Callable[[], bool]) -> None:
    chunks = chunk_pages(pages, settings.chunk_size, settings.chunk_overlap, _store.next_id())
    vectors = []
    for start in range(0, len(chunks), _BATCH):
        if should_stop():
            raise Cancelled
        vectors.append(_embedder.encode([c.text for c in chunks[start : start + _BATCH]]))
    if vectors:
        _store.add(chunks, np.vstack(vectors))


def add_version(pages: list[Page], should_stop: Callable[[], bool] = lambda: False) -> None:
    """Nhúng một phiên bản TRƯỚC khi đánh dấu 'ready'. Chỉ ném Cancelled khi máy chủ đang tắt."""
    try:
        _embed(pages, should_stop)
        _store.save(settings.index_dir)
    except Cancelled:
        raise
    except EmbeddingUnavailable as exc:
        logger.warning("%s", exc)
    except Exception:
        logger.exception("Không nhúng được phiên bản, trợ lý tạm thời chưa dùng được tài liệu này")


def refresh(sessions: sessionmaker[Session], should_stop: Callable[[], bool] = lambda: False) -> None:
    """Đồng bộ với CSDL, và nhúng bù những tài liệu trước đó chưa nhúng được."""

    def add(_: int, pages: list[Page]) -> None:
        _embed(pages, should_stop)
        _store.save(settings.index_dir)  # nhúng tốn thời gian nên lưu ngay từng tài liệu

    try:
        if sync_index(_store, sessions, add, should_stop):
            _store.save(settings.index_dir)
    except Cancelled:
        return  # lần khởi động sau nhúng tiếp
    except EmbeddingUnavailable as exc:
        logger.warning("%s", exc)
    except Exception:
        logger.exception("Không cập nhật được kho vector")


def retrieve(question: str, k: int, allowed_versions: set[int] | None = None) -> list[tuple[Chunk, float]]:
    """k đoạn gần nghĩa với câu hỏi nhất, kèm độ tương đồng. Ném EmbeddingUnavailable nếu thiếu mô hình."""
    return _store.search(_embedder.encode_query(question), k, allowed_versions)
