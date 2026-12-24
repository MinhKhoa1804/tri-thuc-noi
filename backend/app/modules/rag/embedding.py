"""Tạo vector nhúng (embedding) — được dùng thư viện sentence-transformers.

Phụ trách: Nguyễn Đức Anh.
"""

from __future__ import annotations

import numpy as np


class Embedder:
    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self._model = None  # nạp lười khi dùng lần đầu

    def encode(self, texts: list[str]) -> np.ndarray:
        """Trả về ma trận (len(texts), d), mỗi hàng đã chuẩn hoá L2."""
        raise NotImplementedError("Đức Anh: tự cài đặt")
