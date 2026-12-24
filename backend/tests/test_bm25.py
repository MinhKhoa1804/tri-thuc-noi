"""Test đặc tả cho BM25 (Hưng). Cần vn_text của Hải chạy được trước."""

from app.contracts import Page
from app.modules.search.bm25 import BM25Index


def _index() -> BM25Index:
    idx = BM25Index()
    idx.add_pages(
        [
            Page(1, 1, "Thuật toán sắp xếp nhanh (quicksort) có độ phức tạp trung bình O(n log n)."),
            Page(1, 2, "Danh sách liên kết đơn gồm các nút, mỗi nút trỏ tới nút kế tiếp."),
        ],
        document_title="Giáo trình KTLT",
    )
    idx.add_pages([Page(2, 1, "Cây nhị phân tìm kiếm hỗ trợ tìm kiếm O(log n).")], "Bài giảng CTDL")
    return idx


def test_search_returns_right_page():
    hits = _index().search("sắp xếp nhanh")
    assert hits[0].version_id == 1 and hits[0].page_no == 1


def test_search_without_accents():
    hits = _index().search("danh sach lien ket")
    assert hits and hits[0].page_no == 2


def test_snippet_marks_keyword():
    hits = _index().search("nhị phân")
    assert "<mark>" in hits[0].snippet


def test_permission_filter():
    hits = _index().search("tìm kiếm", allowed_versions={1})
    assert all(h.version_id == 1 for h in hits)
