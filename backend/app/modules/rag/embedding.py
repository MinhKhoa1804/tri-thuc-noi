"""Tạo vector nhúng bằng thư viện sentence-transformers, chạy cục bộ.

Người trình bày: Nguyễn Đức Anh.
"""

from __future__ import annotations

import threading
from pathlib import Path

import numpy as np


class EmbeddingUnavailable(RuntimeError):
    """Máy chủ chưa có mô hình nhúng."""


class Embedder:
    """Bọc mô hình nhúng; chỉ nạp vào RAM khi dùng lần đầu (mất vài giây).

    Họ mô hình E5 được huấn luyện với tiền tố khác nhau cho câu hỏi và cho đoạn văn; thiếu tiền tố
    thì kết quả kém đi. Vì vậy có hai hàm riêng: encode cho đoạn văn, encode_query cho câu hỏi.
    """

    def __init__(self, model_path: str) -> None:
        self.model_path = model_path
        is_e5 = "e5" in Path(model_path).name.lower()
        self._passage_prefix, self._query_prefix = ("passage: ", "query: ") if is_e5 else ("", "")
        self._model = None
        self._lock = threading.Lock()

    def _load(self):
        with self._lock:  # hai luồng cùng cần thì chỉ nạp một lần
            if self._model is None:
                if not Path(self.model_path).is_dir():
                    raise EmbeddingUnavailable(
                        "Chưa tải mô hình nhúng, hãy chạy scripts/setup_embedding.py"
                    )
                from sentence_transformers import SentenceTransformer  # nạp thư viện này rất chậm

                self._model = SentenceTransformer(
                    self.model_path, device="cpu", local_files_only=True
                )
            return self._model

    def encode(self, texts: list[str]) -> np.ndarray:
        """Nhúng các đoạn văn: ma trận (len(texts), d), mỗi hàng đã chuẩn hoá L2."""
        return self._encode([self._passage_prefix + text for text in texts])

    def encode_query(self, question: str) -> np.ndarray:
        """Nhúng một câu hỏi: vector (d,) đã chuẩn hoá L2."""
        return self._encode([self._query_prefix + question])[0]

    def _encode(self, texts: list[str]) -> np.ndarray:
        return self._load().encode(
            texts, batch_size=16, normalize_embeddings=True, show_progress_bar=False
        )
