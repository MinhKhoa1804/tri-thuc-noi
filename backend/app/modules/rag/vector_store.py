"""Kho vector + tìm kiếm tương đồng cosine — PHẦN CỐT LÕI, nhóm tự viết.

Phụ trách: Nguyễn Đức Anh.

Ràng buộc: tự viết bằng numpy (không dùng FAISS/Chroma) để giải thích được
khi vấn đáp; báo cáo nêu độ phức tạp O(N·d) và hướng tối ưu (chuẩn hoá vector
trước để cosine = tích vô hướng; IVF/HNSW là hướng phát triển).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from app.contracts import Chunk


class VectorStore:
    def add(self, chunks: list[Chunk], vectors: np.ndarray) -> None:
        """vectors có shape (len(chunks), d)."""
        raise NotImplementedError("Đức Anh: tự cài đặt")

    def remove_version(self, version_id: int) -> None:
        raise NotImplementedError("Đức Anh: tự cài đặt")

    def search(
        self, query_vector: np.ndarray, k: int, allowed_versions: set[int] | None = None
    ) -> list[tuple[Chunk, float]]:
        """Trả về k cặp (chunk, cosine) có cosine lớn nhất, giảm dần."""
        raise NotImplementedError("Đức Anh: tự cài đặt")

    def save(self, directory: Path) -> None:
        raise NotImplementedError("Đức Anh: tự cài đặt")

    @classmethod
    def load(cls, directory: Path) -> "VectorStore":
        raise NotImplementedError("Đức Anh: tự cài đặt")
