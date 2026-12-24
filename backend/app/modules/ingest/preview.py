"""Vẽ trang tài liệu thành ảnh để người dùng đọc đúng như bản gốc. Người trình bày: Ngô Đức Hải.

Văn bản trích xuất chỉ dành cho tìm kiếm và trợ lý: nó mất bảng, hình và định dạng.
Gửi ảnh từng trang chứ không gửi cả tệp PDF, vì người chỉ có quyền XEM không được nhận tệp để tải về.
"""

from __future__ import annotations

import threading
from pathlib import Path

import pymupdf

# PyMuPDF không an toàn khi nhiều luồng cùng dùng, kể cả trên các tệp khác nhau. Máy chủ web phục vụ
# nhiều người bằng nhiều luồng, nên mọi chỗ gọi PyMuPDF phải giữ khoá này, mỗi lần chỉ một trang.
PDF_LOCK = threading.RLock()

_WIDTH = 1400  # điểm ảnh theo chiều ngang: đủ nét trên màn hình thường, mỗi trang khoảng 0,3 giây
_MAX_HEIGHT = 6000


def _open(path: Path) -> pymupdf.Document:
    # Nạp vào bộ nhớ, không giữ tệp mở: Windows không cho xoá tài liệu có tệp đang mở
    return pymupdf.open(stream=path.read_bytes(), filetype="pdf")


def count_pages(path: Path) -> int:
    """Số trang của bản xem trước; 0 nếu chưa có hoặc không mở được."""
    try:
        with PDF_LOCK, _open(path) as document:
            return 0 if document.needs_pass else len(document)
    except (OSError, pymupdf.FileDataError):
        return 0


def render_page(path: Path, page_no: int, scanned: bool) -> tuple[bytes, str]:
    """Ảnh một trang và kiểu nội dung. Trang scan dùng JPEG (nhẹ hơn nhiều), trang chữ dùng PNG (nét)."""
    with PDF_LOCK, _open(path) as document:
        page = document[page_no - 1]
        zoom = min(_WIDTH / page.rect.width, _MAX_HEIGHT / page.rect.height)
        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
        if scanned:
            return pixmap.tobytes("jpeg", jpg_quality=85), "image/jpeg"
        return pixmap.tobytes("png"), "image/png"
