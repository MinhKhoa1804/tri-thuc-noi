"""Lưu tệp học liệu lên đĩa: kiểm tra loại tệp, giới hạn dung lượng, tính mã băm.

Người trình bày: Khoa. Giải thích: docs/giai_thich/library.md
"""

from __future__ import annotations

import hashlib
import uuid
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from app.core.config import settings

_BLOCK = 1024 * 1024  # đọc từng khối 1 MB, không nạp cả tệp vào bộ nhớ

# DOCX và PPTX thực chất là tệp ZIP; mỗi loại luôn có một tệp con đặc trưng bên trong
_OFFICE_MARKER = {"docx": "word/document.xml", "pptx": "ppt/presentation.xml"}


class UnsupportedFile(ValueError):
    """Sai định dạng, hoặc nội dung không khớp phần mở rộng."""


class FileTooLarge(ValueError):
    """Vượt quá settings.max_upload_mb."""


@dataclass(frozen=True)
class StoredFile:
    relative_path: str  # tương đối so với storage_dir, để chuyển máy vẫn dùng được
    file_type: str
    sha256: str


def _check_content(path: Path, file_type: str) -> None:
    """Xem nội dung thật của tệp, vì phần mở rộng thì ai cũng đổi được."""
    if file_type == "pdf":
        with path.open("rb") as f:
            valid = b"%PDF-" in f.read(1024)
    else:
        try:
            with zipfile.ZipFile(path) as archive:
                valid = _OFFICE_MARKER[file_type] in archive.namelist()
        except zipfile.BadZipFile:
            valid = False
    if not valid:
        raise UnsupportedFile(f"Nội dung tệp không phải định dạng {file_type.upper()} hợp lệ")


def save(source: BinaryIO, original_name: str) -> StoredFile:
    """Lưu tệp tải lên và trả về thông tin để ghi CSDL. Độ phức tạp O(dung lượng tệp).

    Tên trên đĩa do server sinh ngẫu nhiên, không dùng tên người dùng gửi lên. Nhờ vậy
    tên kiểu "../../app.db" không thể ghi đè tệp khác, và hai tệp trùng tên không đè nhau.
    """
    file_type = Path(original_name).suffix.lower().lstrip(".")
    if file_type not in {"pdf", *_OFFICE_MARKER}:
        raise UnsupportedFile("Chỉ nhận tệp PDF, DOCX hoặc PPTX")

    name = uuid.uuid4().hex
    # Chia thư mục con theo 2 ký tự đầu để không dồn hàng nghìn tệp vào một chỗ
    relative = Path(name[:2]) / f"{name}.{file_type}"
    target = settings.storage_dir / relative
    target.parent.mkdir(parents=True, exist_ok=True)

    digest, size = hashlib.sha256(), 0
    try:
        with target.open("wb") as out:
            while block := source.read(_BLOCK):
                size += len(block)
                if size > settings.max_upload_mb * _BLOCK:
                    raise FileTooLarge(f"Tệp vượt quá {settings.max_upload_mb} MB")
                digest.update(block)
                out.write(block)
        _check_content(target, file_type)
    except BaseException:
        target.unlink(missing_ok=True)  # không để lại tệp dở dang
        raise
    return StoredFile(relative.as_posix(), file_type, digest.hexdigest())


def full_path(relative_path: str) -> Path:
    return settings.storage_dir / relative_path


def preview_path(path: Path) -> Path:
    """Tệp PDF dùng để hiện trang: PDF thì là chính nó, DOCX và PPTX thì là bản đổi sang PDF nằm bên cạnh."""
    return path if path.suffix == ".pdf" else path.with_name(path.name + ".pdf")


def remove(relative_path: str) -> None:
    path = full_path(relative_path)
    path.unlink(missing_ok=True)
    preview_path(path).unlink(missing_ok=True)
