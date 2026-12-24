"""Đổi DOCX, PPTX sang PDF bằng Microsoft Office cài trên máy chủ. Người trình bày: Ngô Đức Hải.

Tệp Word không lưu vị trí ngắt trang: chỉ chương trình dàn trang như Word mới biết chữ nào ở trang mấy.
Có bản PDF thì trang đọc giống hệt bản gốc, và số trang trong dẫn nguồn là số trang thật.

Máy không có Office (hoặc đổi thất bại) thì trả None, hệ thống quay về đọc thẳng nội dung tệp.
Office chạy ẩn trong một tiến trình riêng, đã tắt macro, và bị dừng nếu quá thời gian cho phép.
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

from app.core.config import settings
from app.modules.library import storage

logger = logging.getLogger(__name__)

_SCRIPT = Path(__file__).with_name("office_to_pdf.ps1")
_TIMEOUT = 600  # giây; giáo trình 443 trang mất khoảng 1 phút


def make_preview(source: Path, should_stop: Callable[[], bool] = lambda: False) -> Path | None:
    """Trả về tệp PDF dùng để xem. PDF thì là chính nó; DOCX, PPTX thì đổi một lần rồi dùng lại."""
    target = storage.preview_path(source)
    if target.is_file():
        return target
    if not settings.office_preview or sys.platform != "win32":
        return None
    try:
        return target if _convert(source, target, should_stop) else None
    except OSError:  # hết đĩa, thiếu PowerShell...: không có bản xem trước thì vẫn đọc được văn bản
        logger.warning("Không tạo được bản xem trước cho %s", source.name, exc_info=True)
        return None


def _convert(source: Path, target: Path, should_stop: Callable[[], bool]) -> bool:
    with tempfile.TemporaryDirectory(prefix="ttn-office-", ignore_cleanup_errors=True) as folder:
        # Đưa cho Office một bản sao: tệp gốc không bị khoá, nên vẫn xoá được tài liệu trong lúc đổi
        copy, result = Path(folder) / f"nguon{source.suffix}", Path(folder) / "ket-qua.pdf"
        copy.write_bytes(source.read_bytes())
        if not _run_office(copy, result, should_stop):
            return False
        # Ghi qua tệp tạm rồi đổi tên, để không bao giờ có bản xem trước chép dở
        temporary = target.with_name(target.name + ".tmp")
        temporary.write_bytes(result.read_bytes())
        os.replace(temporary, target)
    return True


def _run_office(source: Path, target: Path, should_stop: Callable[[], bool]) -> bool:
    pid_file, log = source.with_name("pid.txt"), source.with_name("log.txt")
    command = [
        "powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(_SCRIPT),
        "-Source", str(source), "-Target", str(target), "-PidFile", str(pid_file),
    ]  # fmt: skip
    deadline = time.monotonic() + _TIMEOUT
    with log.open("wb") as output:
        process = subprocess.Popen(
            command, stdout=output, stderr=output, creationflags=subprocess.CREATE_NO_WINDOW
        )
        while process.poll() is None:
            if should_stop() or time.monotonic() > deadline:
                process.kill()
                process.wait()
                _kill_office(pid_file)
                logger.warning("Dừng đổi %s sang PDF: quá thời gian hoặc máy chủ đang tắt", source.suffix)
                return False
            time.sleep(0.2)
    if process.returncode == 0 and target.is_file():
        return True
    _kill_office(pid_file)
    logger.warning("Không đổi được %s sang PDF: %s", source.suffix, log.read_text("utf-8", "replace")[:500])
    return False


def _kill_office(pid_file: Path) -> None:
    """Chỉ dừng đúng tiến trình Office do script mở, không đụng cửa sổ Word người dùng đang làm việc."""
    if pid_file.is_file() and (pid := pid_file.read_text("ascii", "ignore").strip()).isdigit():
        subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True, check=False)
