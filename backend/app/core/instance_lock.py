"""Khoá để mỗi lúc chỉ một chương trình dùng thư mục chỉ mục: máy chủ, hoặc lệnh phục hồi dữ liệu."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


class AlreadyRunning(RuntimeError):
    """Chương trình khác đang giữ khoá."""


@contextmanager
def instance_lock(directory: Path, wait_seconds: float = 3) -> Iterator[None]:
    """Giữ khoá trong suốt khối `with`.

    Mượn cơ chế khoá tệp của SQLite: chạy được trên cả Windows và Linux, và chương trình bị tắt đột
    ngột thì hệ điều hành tự nhả khoá (khác với cách tạo một tệp đánh dấu rồi quên xoá).
    """
    directory.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(
        directory / "server.lock", timeout=wait_seconds, isolation_level=None, check_same_thread=False
    )
    try:
        try:
            connection.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError as exc:
            if exc.sqlite_errorcode != sqlite3.SQLITE_BUSY:
                raise
            raise AlreadyRunning("Máy chủ Tri Thức Nội (hoặc lệnh phục hồi dữ liệu) đang chạy") from exc
        yield
    finally:
        connection.close()
