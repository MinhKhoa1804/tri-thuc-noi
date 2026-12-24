"""Chia nhỏ văn bản cho RAG — PHẦN CỐT LÕI, nhóm tự viết.

Người trình bày: Nguyễn Đức Anh. Giải thích: docs/giai_thich/rag_truy_hoi.md

Vì sao phải chia: mô hình nhúng nén cả đoạn thành MỘT vector. Đoạn quá dài thì nhiều ý trộn lẫn,
vector không đại diện rõ cho ý nào; đoạn quá ngắn thì thiếu ngữ cảnh để trả lời.

Quy tắc:
- Mỗi chunk nằm gọn trong MỘT trang, để dẫn nguồn đúng số trang.
- Chunk là một khúc nguyên văn của trang (cắt theo vị trí), nên trích dẫn luôn khớp bản gốc.
- Cắt ở cuối câu hoặc cuối dòng; câu dài hơn cả chunk mới phải cắt ở khoảng trắng.
- Hai chunk liền nhau chồng lấn khoảng `overlap` ký tự, để ý nằm ngay chỗ cắt không bị đứt đôi.
"""

from __future__ import annotations

import re
from bisect import bisect_right

from app.contracts import Chunk, Page

MIN_CHUNK = 50  # phần đuôi ngắn hơn mức này thì gộp vào chunk trước

# Cuối câu: dấu . ! ? … rồi tới khoảng trắng, hoặc xuống dòng. (?<!\d) để không cắt sau số thứ tự
# như "Chương 1. Tổng quan" hay "2. Con trỏ".
_SENTENCE_END = re.compile(r"(?<!\d)[.!?…]+[\"”')\]]*\s+|\n+")
_SPACE = re.compile(r"\s")


def _last_space(text: str, low: int, high: int) -> int:
    """Vị trí ngay sau khoảng trắng cuối cùng trong text[low:high]; không có thì trả về high."""
    for i in range(high - 1, low, -1):
        if text[i].isspace():
            return i + 1
    return high


def split_spans(text: str, size: int, overlap: int) -> list[tuple[int, int]]:
    """Các đoạn [đầu, cuối) của text, theo thuật toán tham lam.

    Từ `start`, lấy điểm cuối câu XA NHẤT mà đoạn vẫn không quá `size` ký tự. Đoạn sau lùi lại
    `overlap` ký tự so với chỗ vừa cắt. O(n), cộng O(log n) tìm nhị phân cho mỗi chunk.
    """
    boundaries = [m.end() for m in _SENTENCE_END.finditer(text)]
    spans: list[tuple[int, int]] = []
    start = previous_end = 0
    while previous_end < len(text):
        limit = start + size
        if limit >= len(text):
            end = len(text)
        else:
            i = bisect_right(boundaries, limit) - 1
            if i >= 0 and boundaries[i] > previous_end:
                end = boundaries[i]
            elif start < previous_end:
                # Phần chồng lấn chiếm chỗ của câu kế tiếp: bỏ chồng lấn rồi thử lại
                start = previous_end
                continue
            else:
                end = _last_space(text, start, limit)  # một câu dài hơn cả chunk
        if len(text) - end < MIN_CHUNK:
            end = len(text)
        spans.append((start, end))
        previous_end = end
        start = _overlap_start(text, boundaries, start, end, overlap)
    return spans


def _overlap_start(text: str, boundaries: list[int], start: int, end: int, overlap: int) -> int:
    """Chỗ bắt đầu chunk kế tiếp: đầu câu nếu có, không thì đầu một từ, trong `overlap` ký tự cuối."""
    earliest = max(end - overlap, start + 1)
    if overlap == 0 or earliest >= end:
        return end
    i = bisect_right(boundaries, earliest - 1)
    if i < len(boundaries) and boundaries[i] < end:
        return boundaries[i]
    space = _SPACE.search(text, earliest - 1, end)
    return space.end() if space else end


def chunk_pages(pages: list[Page], size: int, overlap: int, start_id: int = 0) -> list[Chunk]:
    """Chia các trang thành chunk; chunk_id tăng dần bắt đầu từ start_id. O(tổng số ký tự)."""
    if not 0 <= overlap < size:
        raise ValueError("Cần 0 <= overlap < size")
    chunks: list[Chunk] = []
    for page in pages:
        for start, end in split_spans(page.text, size, overlap):
            text = page.text[start:end].strip()
            if text:
                chunks.append(Chunk(start_id + len(chunks), page.version_id, page.page_no, text))
    return chunks
