"""Kho vector + tìm theo độ tương đồng cosine — PHẦN CỐT LÕI, nhóm tự viết bằng numpy.

Người trình bày: Nguyễn Đức Anh. Giải thích: docs/giai_thich/rag_truy_hoi.md

Mỗi chunk là một vector d chiều; hai đoạn gần nghĩa thì vector gần cùng hướng. Độ gần đo bằng
cosine của góc giữa hai vector:  cos(a, b) = (a · b) / (|a| |b|).
Mọi vector được chuẩn hoá về độ dài 1 ngay khi thêm vào, nên cosine chỉ còn là tích vô hướng, và
điểm của CẢ kho tính bằng một phép nhân ma trận (N x d) với vector (d): O(N·d).
"""

from __future__ import annotations

import json
import os
import threading
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from app.contracts import Chunk

_FILE_NAME = "vectors.npz"


def _unit_rows(matrix: np.ndarray) -> np.ndarray:
    """Chia mỗi hàng cho độ dài của nó. Hàng toàn 0 giữ nguyên để không chia cho 0."""
    lengths = np.linalg.norm(matrix, axis=1, keepdims=True)
    return matrix / np.where(lengths == 0, 1, lengths)


@dataclass(frozen=True)
class _Snapshot:
    """Trạng thái kho tại một thời điểm: hàng i của vectors và versions ứng với chunks[i]."""

    chunks: list[Chunk]
    versions: np.ndarray  # (N,)
    vectors: np.ndarray  # (N, d)


_EMPTY = _Snapshot([], np.zeros(0, dtype=np.int64), np.zeros((0, 0), dtype=np.float32))


class VectorStore:
    """An toàn đa luồng nhờ "chép rồi thay": mỗi lần sửa tạo một _Snapshot mới rồi gán đè.

    Người đang tìm vẫn dùng bản cũ trọn vẹn, nên tìm kiếm không cần khoá. Khoá chỉ để hai lần
    sửa không đè lên nhau.
    """

    def __init__(self, signature: str = "") -> None:
        # Tên mô hình và cách chia chunk. Đổi một trong hai thì vector cũ không so được với mới
        self.signature = signature
        self._data = _EMPTY
        self._lock = threading.RLock()

    def __len__(self) -> int:
        return len(self._data.chunks)

    def version_ids(self) -> set[int]:
        return set(self._data.versions.tolist())

    def next_id(self) -> int:
        """chunk_id chưa dùng, để truyền vào chunk_pages(start_id=...)."""
        return max((c.chunk_id for c in self._data.chunks), default=-1) + 1

    def add(self, chunks: list[Chunk], vectors: np.ndarray) -> None:
        """Thêm chunk; vectors có shape (len(chunks), d). Phiên bản đã có thì được thay thế.

        O(N·d) vì chép lại ma trận; đổi lại, tìm kiếm luôn nhân trên một ma trận liền mạch.
        """
        vectors = np.asarray(vectors, dtype=np.float32)
        if vectors.ndim != 2 or len(vectors) != len(chunks):
            raise ValueError("Số vector phải bằng số chunk")
        if not np.isfinite(vectors).all():
            raise ValueError("Vector chứa giá trị không hợp lệ (NaN hoặc vô cực)")
        if not chunks:
            return
        versions = np.array([c.version_id for c in chunks], dtype=np.int64)
        with self._lock:
            old = self._without(set(versions.tolist()))
            if old.chunks and old.vectors.shape[1] != vectors.shape[1]:
                raise ValueError("Số chiều vector khác với kho hiện tại")
            unit = _unit_rows(vectors)
            self._data = _Snapshot(
                old.chunks + chunks,
                np.concatenate([old.versions, versions]),
                np.vstack([old.vectors, unit]) if old.chunks else unit,
            )

    def remove_version(self, version_id: int) -> None:
        """Gỡ mọi chunk của một phiên bản. O(N·d)."""
        with self._lock:
            self._data = self._without({version_id})

    def _without(self, version_ids: set[int]) -> _Snapshot:
        data = self._data
        keep = ~np.isin(data.versions, list(version_ids))
        if keep.all():
            return data
        chunks = [c for c, kept in zip(data.chunks, keep, strict=True) if kept]
        return _Snapshot(chunks, data.versions[keep], data.vectors[keep]) if chunks else _EMPTY

    def search(
        self, query_vector: np.ndarray, k: int, allowed_versions: set[int] | None = None
    ) -> list[tuple[Chunk, float]]:
        """Trả về tối đa k cặp (chunk, cosine) có cosine lớn nhất, giảm dần.

        allowed_versions: chỉ xét các phiên bản người hỏi được xem; None là không giới hạn.

        1. Tích vô hướng với mọi hàng:                       O(N·d)
        2. Loại hàng không được phép (điểm = -vô cực):       O(N)
        3. argpartition đưa k điểm lớn nhất về một phía:     O(N), rẻ hơn sắp xếp tất cả
        4. Sắp xếp riêng k phần tử đó:                       O(k log k)
        """
        data = self._data
        query = np.asarray(query_vector, dtype=np.float32).reshape(1, -1)
        allowed = len(data.chunks)
        if allowed == 0 or k <= 0:
            return []
        scores = data.vectors @ _unit_rows(query)[0]
        if allowed_versions is not None:
            mask = np.isin(data.versions, list(allowed_versions))
            scores[~mask] = -np.inf
            allowed = int(mask.sum())
        k = min(k, allowed)
        if k == 0:
            return []
        top = np.argpartition(-scores, k - 1)[:k]
        top = top[np.lexsort((top, -scores[top]))]  # điểm giảm dần, bằng điểm thì theo thứ tự thêm
        return [(data.chunks[i], float(scores[i])) for i in top]

    def save(self, directory: Path) -> None:
        """Ghi vector và chunk vào MỘT tệp .npz, qua tệp tạm để không bao giờ có tệp ghi dở."""
        data = self._data
        about = {"signature": self.signature, "chunks": [asdict(c) for c in data.chunks]}
        text = np.frombuffer(json.dumps(about, ensure_ascii=False).encode("utf-8"), dtype=np.uint8)
        directory.mkdir(parents=True, exist_ok=True)
        temporary = directory / (_FILE_NAME + ".tmp")
        with temporary.open("wb") as file:
            np.savez(file, about=text, vectors=data.vectors)
        os.replace(temporary, directory / _FILE_NAME)

    @classmethod
    def load(cls, directory: Path) -> VectorStore:
        """Đọc từ đĩa; chưa có tệp thì trả về kho rỗng. Tệp hỏng thì ném ValueError."""
        path = directory / _FILE_NAME
        if not path.is_file():
            return cls()
        try:
            # allow_pickle=False: tệp dữ liệu không bao giờ được chạy như mã
            with np.load(path, allow_pickle=False) as file:
                about = json.loads(file["about"].tobytes().decode("utf-8"))
                vectors = file["vectors"]
            store = cls(about["signature"])
            store.add([Chunk(**c) for c in about["chunks"]], vectors)
        except (ValueError, KeyError, TypeError, OSError, zipfile.BadZipFile) as exc:
            raise ValueError(f"Tệp vector {path} không dùng được") from exc
        return store
