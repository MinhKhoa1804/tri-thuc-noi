"""Xử lý văn bản tiếng Việt — PHẦN CỐT LÕI, nhóm tự viết.

Phụ trách: Ngô Đức Hải. Mô-đun search và rag đều dùng các hàm ở đây,
nên chữ ký hàm là hợp đồng: không đổi khi chưa báo nhóm.

Yêu cầu (xem tests/test_vn_text.py):
- normalize(): chuẩn hoá Unicode về NFC, sửa lỗi dấu kiểu cũ/mới
  ("hoà" vs "hòa" — chọn MỘT quy ước và ghi vào báo cáo), chữ thường,
  gộp khoảng trắng.
- remove_accents(): "Kỹ thuật lập trình" -> "ky thuat lap trinh"; đ/Đ -> d.
- tokenize(): tách từ ghép tiếng Việt (được dùng underthesea/pyvi),
  bỏ dấu câu, trả về danh sách token đã normalize.
"""

from __future__ import annotations


def normalize(text: str) -> str:
    """Chuẩn hoá Unicode (NFC), chữ thường, gộp khoảng trắng."""
    raise NotImplementedError("Hải: tự cài đặt")


def remove_accents(text: str) -> str:
    """Bỏ dấu tiếng Việt, giữ nguyên các ký tự khác."""
    raise NotImplementedError("Hải: tự cài đặt")


def tokenize(text: str) -> list[str]:
    """Tách từ, trả về token đã normalize; từ ghép nối bằng '_' (vd. 'lập_trình')."""
    raise NotImplementedError("Hải: tự cài đặt")
