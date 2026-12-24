"""Sinh bộ ôn tập ở luồng nền: một bộ có thể mất vài phút. Người trình bày: Nguyễn Đức Anh.

Tách khỏi hàng đợi của ingest để tệp mới tải lên không phải chờ. Chỉ một luồng, vì mỗi lần LLM chạy đã
dùng hết CPU. Việc cần làm nằm trong CSDL (status = "pending"), nên máy chủ khởi động lại không mất việc.
"""

from __future__ import annotations

import queue
import threading

from app.core.db import SessionLocal
from app.modules.study import service

_waiting: queue.Queue[int] = queue.Queue()
_stopping = threading.Event()
_worker: threading.Thread | None = None


def _run() -> None:
    while not _stopping.is_set():
        try:
            set_id = _waiting.get(timeout=0.5)
        except queue.Empty:
            continue
        service.generate(set_id, SessionLocal, _stopping.is_set)


def start() -> None:
    global _worker
    _stopping.clear()
    with SessionLocal() as db:
        for set_id in service.unfinished_sets(db):
            _waiting.put(set_id)
    # daemon: tắt máy chủ thì không phải chờ LLM viết xong; bộ dang dở được làm lại lần sau
    _worker = threading.Thread(target=_run, name="study", daemon=True)
    _worker.start()


def stop() -> None:
    _stopping.set()
    if _worker is not None:
        _worker.join(timeout=1)


def enqueue(set_id: int) -> None:
    """Gọi SAU khi đã commit bộ mới."""
    _waiting.put(set_id)
