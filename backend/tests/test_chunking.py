"""Test đặc tả cho chunking (Đức Anh)."""

from app.contracts import Page
from app.modules.rag.chunking import chunk_pages


def test_chunk_stays_within_page():
    pages = [Page(1, 1, "Câu một. " * 200), Page(1, 2, "Câu hai. " * 200)]
    chunks = chunk_pages(pages, size=300, overlap=50)
    assert {c.page_no for c in chunks} == {1, 2}
    assert all(len(c.text) <= 300 + 50 for c in chunks)


def test_chunk_ids_increase():
    chunks = chunk_pages([Page(1, 1, "Nội dung. " * 100)], size=200, overlap=20, start_id=10)
    assert [c.chunk_id for c in chunks] == list(range(10, 10 + len(chunks)))
