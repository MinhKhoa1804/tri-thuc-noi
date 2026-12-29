"""Xử lý văn bản tiếng Việt — phần cốt lõi.

Người trình bày: Ngô Đức Hải. Giải thích chi tiết: docs/giai_thich/vn_text.md

Mô-đun search và rag đều dùng các hàm ở đây, nên chữ ký hàm là hợp đồng.

Ba vấn đề cần giải quyết:
1. Một chữ có thể được mã hoá theo nhiều cách. "ệ" có thể là MỘT ký tự (dựng sẵn,
   NFC) hoặc "e" + dấu mũ + dấu nặng (tổ hợp, NFD). Nhìn giống nhau nhưng so sánh
   chuỗi thì khác -> phải đưa về một dạng duy nhất (NFC).
2. Hai kiểu đặt dấu thanh: "hòa/khỏe/thủy" (kiểu cũ) và "hoà/khoẻ/thuỷ" (kiểu mới).
   Ta quy ước đưa tất cả về KIỂU MỚI vì quy tắc đơn giản hơn (xem _unify_tone_position).
3. Tiếng Việt viết cách từng âm tiết: "lập trình" là MỘT từ gồm hai âm tiết. Tách từ
   giúp tìm kiếm chính xác hơn ("lập trình" khác "lập" + "trình" rời rạc).
"""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

# Năm dấu thanh ở dạng ký tự tổ hợp (combining) Unicode:
# huyền, sắc, hỏi, ngã, nặng
_TONE_MARKS = "\u0300\u0301\u0309\u0303\u0323"

# Ở dạng NFD, "hòa" = h, o, <huyền>, a. Kiểu cũ đặt dấu trên "o" của "oa"/"oe"
# và trên "u" của "uy"; kiểu mới đặt trên nguyên âm thứ hai.
# Mẫu: (o)(dấu)(a|e) hoặc (u)(dấu)(y) -> đổi chỗ dấu ra sau nguyên âm thứ hai.
# (?![\u0302\u0306]) loại trừ trường hợp nguyên âm sau là "â", "ă" (a + mũ/trăng),
# vì khi đó không phải cặp oa/oe/uy cần xử lý.
_OLD_STYLE_TONE = re.compile(
    rf"([oO])([{_TONE_MARKS}])([aAeE])(?![\u0302\u0306])|([uU])([{_TONE_MARKS}])([yY])"
)

_WHITESPACE = re.compile(r"\s+")


def _move_tone(match: re.Match) -> str:
    if match.group(1):  # nhánh oa / oe
        return match.group(1) + match.group(3) + match.group(2)
    return match.group(4) + match.group(6) + match.group(5)  # nhánh uy


def _unify_tone_position(text: str) -> str:
    """Đưa cách đặt dấu thanh về kiểu mới: hòa -> hoà, khỏe -> khoẻ, thủy -> thuỷ.

    Làm trên dạng NFD vì ở đó dấu thanh là một ký tự riêng, dễ di chuyển bằng regex.
    Độ phức tạp O(n).
    """
    decomposed = unicodedata.normalize("NFD", text)
    moved = _OLD_STYLE_TONE.sub(_move_tone, decomposed)
    return unicodedata.normalize("NFC", moved)


def fix_unicode(text: str) -> str:
    """Chuẩn hoá mã Unicode (NFC + vị trí dấu) nhưng GIỮ nguyên chữ hoa/thường và khoảng trắng.

    Dùng khi cần văn bản sạch để hiển thị (snippet, trích dẫn).
    """
    return _unify_tone_position(text)


def normalize(text: str) -> str:
    """Chuẩn hoá để so sánh: NFC, vị trí dấu kiểu mới, chữ thường, gộp khoảng trắng.

    Ví dụ: "Kỹ Thuật  Lập   Trình" (dạng NFD) -> "kỹ thuật lập trình". Độ phức tạp O(n).
    """
    text = _unify_tone_position(text).lower()
    return _WHITESPACE.sub(" ", text).strip()


# Bảng chữ không tách được bằng NFD: "đ" là một chữ cái riêng, không phải "d" + dấu.
_SPECIAL = str.maketrans({"đ": "d", "Đ": "D"})


def remove_accents(text: str) -> str:
    """Bỏ toàn bộ dấu tiếng Việt, giữ nguyên chữ hoa/thường và các ký tự khác.

    Cách làm: tách NFD -> bỏ mọi ký tự thuộc loại "Mn" (dấu tổ hợp) -> ghép lại NFC;
    riêng đ/Đ thay bằng bảng. Ví dụ: "Đường đi ngắn nhất" -> "Duong di ngan nhat".
    Độ phức tạp O(n).
    """
    decomposed = unicodedata.normalize("NFD", text.translate(_SPECIAL))
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return unicodedata.normalize("NFC", stripped)


def search_key(text: str) -> str:
    """Dạng để lọc tên theo từ khoá: chữ thường, không dấu. "Đức Anh" và "duc anh" cho cùng kết quả. O(n)."""
    return remove_accents(normalize(text))


@lru_cache(maxsize=1)
def _word_tokenizer():
    """Nạp underthesea lần đầu khi cần (mất vài giây), các lần sau dùng lại."""
    from underthesea import word_tokenize

    return word_tokenize


def _is_word(token: str) -> bool:
    """Token có ít nhất một chữ hoặc số thì giữ; toàn dấu câu thì bỏ."""
    return any(ch.isalnum() for ch in token)


def tokenize(text: str) -> list[str]:
    """Tách từ: trả về danh sách token đã chuẩn hoá, từ ghép nối bằng "_".

    Ví dụ: "Kỹ thuật lập trình, cấu trúc dữ liệu!"
        -> ["kỹ_thuật", "lập_trình", "cấu_trúc", "dữ_liệu"]

    Bước tách từ ghép dùng mô hình CRF của underthesea (thư viện được phép dùng);
    phần chuẩn hoá trước/sau do nhóm viết. Độ phức tạp ~O(n).
    """
    if not text or not text.strip():
        return []
    clean = _WHITESPACE.sub(" ", fix_unicode(text)).strip()
    tokens: list[str] = []
    for word in _word_tokenizer()(clean):
        word = word.lower().strip()
        if _is_word(word):
            tokens.append(word.replace(" ", "_"))
    return tokens


def syllables(token: str) -> list[str]:
    """Tách token từ ghép về các âm tiết: "lập_trình" -> ["lập", "trình"].

    Mô-đun search dùng để vẫn tìm được khi cách tách từ của truy vấn khác của tài liệu.
    """
    return [s for s in token.split("_") if s]
