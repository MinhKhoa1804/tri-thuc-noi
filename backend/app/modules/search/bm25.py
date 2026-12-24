"""Chỉ mục ngược + xếp hạng BM25 — PHẦN CỐT LÕI, nhóm tự viết.

Phụ trách: Trần Vũ Hưng.

Ràng buộc:
- KHÔNG dùng thư viện BM25/tìm kiếm có sẵn (rank_bm25, Whoosh, Elasticsearch...).
- Tài liệu đơn vị = một Page (để trả được số trang).
- Gõ không dấu vẫn tìm được: lập chỉ mục song song cho token có dấu và
  token đã bỏ dấu (dùng vn_text.remove_accents); truy vấn có dấu thì ưu tiên
  khớp có dấu.
- Lưu/đọc chỉ mục ra đĩa (settings.index_dir) để khởi động lại không mất.
- Báo cáo phải có độ phức tạp của add() và search().

Công thức BM25 (k1=1.5, b=0.75):
    score(D,Q) = Σ IDF(q) * f(q,D)*(k1+1) / (f(q,D) + k1*(1 - b + b*|D|/avgdl))
    IDF(q) = ln( (N - n(q) + 0.5) / (n(q) + 0.5) + 1 )
"""

from __future__ import annotations

from pathlib import Path

from app.contracts import Page, SearchHit


class BM25Index:
    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b

    def add_pages(self, pages: list[Page], document_title: str) -> None:
        """Thêm các trang của một phiên bản tài liệu vào chỉ mục."""
        raise NotImplementedError("Hưng: tự cài đặt")

    def remove_version(self, version_id: int) -> None:
        """Gỡ toàn bộ trang của một phiên bản (khi có phiên bản mới / xoá tài liệu)."""
        raise NotImplementedError("Hưng: tự cài đặt")

    def search(
        self, query: str, k: int = 10, allowed_versions: set[int] | None = None
    ) -> list[SearchHit]:
        """Trả về tối đa k kết quả, điểm giảm dần.

        allowed_versions: chỉ trả về các phiên bản người dùng được phép xem
        (mô-đun library tính sẵn tập này theo phân quyền).
        """
        raise NotImplementedError("Hưng: tự cài đặt")

    def save(self, directory: Path) -> None:
        raise NotImplementedError("Hưng: tự cài đặt")

    @classmethod
    def load(cls, directory: Path) -> "BM25Index":
        raise NotImplementedError("Hưng: tự cài đặt")


def make_snippet(text: str, query_tokens: list[str], width: int = 200) -> str:
    """Cắt đoạn ~width ký tự quanh vị trí khớp đầu tiên, bọc từ khoá bằng <mark>."""
    raise NotImplementedError("Hưng: tự cài đặt")
