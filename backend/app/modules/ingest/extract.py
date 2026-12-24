"""Trích xuất văn bản từ PDF / DOCX / PPTX, gọi OCR khi trang là ảnh scan.

Phụ trách: Ngô Đức Hải.

Được dùng thư viện để ĐỌC tệp (PyMuPDF, python-docx, python-pptx, Tesseract).
Phần nhóm tự viết: phát hiện trang scan, ghép/làm sạch văn bản, quy ước trang
cho DOCX, hậu xử lý kết quả OCR tiếng Việt.
"""

from __future__ import annotations

from pathlib import Path

from app.contracts import Page

SUPPORTED = {".pdf", ".docx", ".pptx"}


def extract(path: Path, version_id: int) -> list[Page]:
    """Đọc tệp và trả về danh sách trang (page_no từ 1).

    - PDF: mỗi trang PDF là một Page; trang gần như không có chữ
      (< 30 ký tự) thì render ảnh và chạy OCR, đặt from_ocr=True.
    - PPTX: mỗi slide là một Page (gồm cả ghi chú của slide).
    - DOCX: cắt thành khối ~3000 ký tự, mỗi khối là một Page.

    Ném ValueError nếu định dạng không hỗ trợ.
    """
    raise NotImplementedError("Hải: tự cài đặt")
