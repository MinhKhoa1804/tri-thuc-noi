"""Chia nhỏ văn bản cho RAG — PHẦN CỐT LÕI, nhóm tự viết.

Phụ trách: Nguyễn Đức Anh.

Yêu cầu:
- Mỗi Chunk nằm gọn trong MỘT trang (để dẫn nguồn đúng số trang).
- Ưu tiên cắt ở ranh giới câu/đoạn; không cắt giữa từ.
- Độ dài ~size ký tự, chồng lấn ~overlap ký tự giữa hai chunk liền kề.
- Bỏ chunk quá ngắn (< 50 ký tự) trừ khi trang chỉ có chừng đó.
"""

from __future__ import annotations

from app.contracts import Chunk, Page


def chunk_pages(pages: list[Page], size: int, overlap: int, start_id: int = 0) -> list[Chunk]:
    """Chia các trang thành chunk; chunk_id tăng dần bắt đầu từ start_id."""
    raise NotImplementedError("Đức Anh: tự cài đặt")
