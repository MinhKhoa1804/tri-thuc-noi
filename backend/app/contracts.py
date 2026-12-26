"""Hợp đồng dữ liệu dùng chung giữa các mô-đun.

Đây là "ngôn ngữ chung" của cả nhóm: mô-đun nào cũng chỉ trao đổi dữ liệu
qua các kiểu dưới đây. KHÔNG tự ý đổi tên trường; muốn đổi phải báo nhóm
trưởng và cập nhật docs/API_CONTRACT.md trong cùng commit.

Luồng dữ liệu:
    tệp tải lên --(ingest)--> list[Page] --(rag.chunking)--> list[Chunk]
    list[Page]  --(search)--> chỉ mục ngược --> list[SearchHit]
    list[Chunk] --(rag)-----> chỉ mục vector --> Answer (kèm list[Citation])
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Role(str, Enum):
    """Vai trò người dùng (phục vụ phân quyền)."""

    ADMIN = "admin"  # quản trị viên tối cao, luôn chỉ có một người
    CO_ADMIN = "co_admin"  # đồng quản trị viên
    LECTURER = "lecturer"  # giảng viên
    STUDENT = "student"  # học viên


@dataclass(frozen=True)
class Page:
    """Văn bản của một trang trong một phiên bản tài liệu.

    page_no đánh số từ 1. Với DOCX (không có khái niệm trang cố định),
    mô-đun ingest quy ước mỗi "trang" là một khối khoảng 3000 ký tự.
    Với PPTX, mỗi slide là một trang.
    """

    version_id: int
    page_no: int
    text: str
    from_ocr: bool = False


@dataclass(frozen=True)
class Chunk:
    """Một đoạn văn bản nhỏ dùng cho RAG; luôn biết mình nằm ở trang nào."""

    chunk_id: int
    version_id: int
    page_no: int
    text: str


@dataclass(frozen=True)
class SearchHit:
    """Một kết quả tìm kiếm toàn văn (BM25)."""

    version_id: int
    document_title: str
    page_no: int
    score: float
    snippet: str  # đoạn trích chứa từ khoá, từ khoá bọc trong <mark></mark>


@dataclass(frozen=True)
class Citation:
    """Nguồn dẫn của một câu trả lời."""

    version_id: int
    document_title: str
    page_no: int
    quote: str  # đoạn văn bản gốc đã dùng


@dataclass
class Answer:
    """Câu trả lời của trợ lý.

    found=False nghĩa là học liệu không có thông tin; khi đó text phải nói
    rõ điều này và citations rỗng.
    """

    question: str
    text: str
    found: bool
    citations: list[Citation] = field(default_factory=list)
