"""Nhận dạng chữ trong ảnh bằng Tesseract (thư viện ngoài, chạy cục bộ).

Người trình bày: Ngô Đức Hải.
"""

from __future__ import annotations

import io
import os
import shutil
from functools import lru_cache
from pathlib import Path

import pytesseract
from PIL import Image

from app.core.config import settings
from app.modules.ingest.cleaning import clean_lines, drop_ocr_noise

_PAGE_TIMEOUT = 180  # giây; trang quá phức tạp thì báo lỗi thay vì treo mãi


class OcrUnavailable(RuntimeError):
    """Máy chủ chưa cài Tesseract hoặc thiếu gói ngôn ngữ."""


@lru_cache(maxsize=1)
def _setup() -> None:
    """Tìm Tesseract và gói ngôn ngữ, chỉ làm một lần. (Lỗi thì lần sau sẽ thử lại.)"""
    candidates = [
        settings.tesseract_cmd,
        shutil.which("tesseract"),
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    ]
    command = next((c for c in candidates if c and Path(c).is_file()), None)
    if command is None:
        raise OcrUnavailable("Máy chủ chưa cài Tesseract nên không đọc được trang scan")
    pytesseract.pytesseract.tesseract_cmd = command
    # Tesseract chỉ dùng một luồng cho mỗi trang: chạy nhiều trang song song nhanh hơn để một trang chiếm
    # hết CPU. Đặt ở đây chứ không đặt khi nạp tệp, vì mô hình nhúng cũng đọc biến này lúc khởi động
    # (warm_up) và sẽ chậm đi khoảng 1,5 lần nếu bị giới hạn theo.
    os.environ.setdefault("OMP_THREAD_LIMIT", "1")
    if (settings.tessdata_dir / f"{settings.tesseract_lang}.traineddata").is_file():
        os.environ["TESSDATA_PREFIX"] = str(settings.tessdata_dir)
    if settings.tesseract_lang not in pytesseract.get_languages():
        raise OcrUnavailable(f"Tesseract thiếu gói ngôn ngữ '{settings.tesseract_lang}'")


def read_image(image: Image.Image) -> list[str]:
    """Trả về các dòng chữ trong ảnh, đã làm sạch."""
    _setup()
    text = pytesseract.image_to_string(
        image, lang=settings.tesseract_lang, timeout=_PAGE_TIMEOUT
    )
    return drop_ocr_noise(clean_lines(text))


def read_image_bytes(data: bytes) -> list[str]:
    """Như read_image, nhận ảnh nhúng trong Word/PowerPoint. Ảnh vector (WMF, EMF) thì bỏ qua."""
    try:
        image = Image.open(io.BytesIO(data))
        # Ảnh trong suốt: đặt lên nền trắng, nếu không chữ đen sẽ chìm vào nền đen
        rgba = image.convert("RGBA")
        page = Image.new("RGBA", rgba.size, "white")
        gray = Image.alpha_composite(page, rgba).convert("L")
    except (OSError, Image.DecompressionBombError):
        return []
    return read_image(gray)
