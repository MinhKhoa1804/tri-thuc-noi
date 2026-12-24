"""Hàng đợi xử lý tệp chạy nền, để giảng viên không phải chờ OCR xong mới thấy phản hồi.

Người trình bày: Ngô Đức Hải.

Chỉ một luồng, xử lý lần lượt từng tài liệu: bên trong một tài liệu, OCR đã chạy song song
nhiều trang, nên làm nhiều tài liệu cùng lúc chỉ khiến máy quá tải.

Trạng thái thật của công việc nằm trong CSDL, hàng đợi trong bộ nhớ chỉ để nhắc việc. Vì vậy
máy chủ tắt giữa chừng cũng không mất việc: start() nạp lại từ CSDL.
Lưu ý khi triển khai: chạy MỘT tiến trình uvicorn (không dùng --workers > 1).
"""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor

from app.core.db import SessionLocal
from app.modules.ingest.service import process_version, unfinished_versions
from app.modules.rag import index as rag
from app.modules.search import service as search

_executor: ThreadPoolExecutor | None = None
_stopping = threading.Event()


def start() -> None:
    global _executor
    _stopping.clear()
    _executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ingest")
    search.load()
    rag.load()
    with SessionLocal() as db:
        waiting = unfinished_versions(db)
    refresh_index()
    _executor.submit(rag.warm_up)
    for version_id in waiting:
        enqueue(version_id)


def stop() -> None:
    """Báo luồng nền dừng ở trang kế tiếp và bỏ các việc chưa bắt đầu."""
    global _executor
    _stopping.set()
    if _executor is not None:
        _executor.shutdown(wait=True, cancel_futures=True)
        _executor = None


def refresh_index() -> None:
    """Cập nhật chỉ mục từ khoá và kho vector ở luồng nền, ví dụ sau khi xoá tài liệu."""
    if _executor is not None:
        _executor.submit(search.refresh, SessionLocal, _stopping.is_set)
        _executor.submit(rag.refresh, SessionLocal, _stopping.is_set)


def enqueue(version_id: int) -> None:
    """Gọi SAU khi đã commit phiên bản mới. Hàng đợi chưa bật thì việc vẫn chờ trong CSDL."""
    if _executor is not None:
        _executor.submit(process_version, version_id, SessionLocal, _stopping.is_set)
