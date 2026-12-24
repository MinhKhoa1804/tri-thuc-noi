"""Làm sạch văn bản vừa trích xuất và phát hiện văn bản hỏng — phần nhóm tự viết.

Người trình bày: Ngô Đức Hải. Giải thích: docs/giai_thich/ingest.md
"""

from __future__ import annotations

import re
from collections import Counter

from app.modules.ingest.vn_text import fix_unicode

# Ký tự vô hình hay lẫn trong PDF/Word: gạch nối mềm, khoảng trắng độ rộng 0, BOM
_INVISIBLE = re.compile(r"[\u00ad\u200b-\u200d\u2060\ufeff]")
_CONTROL = re.compile(r"[\x00-\x08\x0e-\x1f\x7f]")
_SPACES = re.compile(r"[ \t\u00a0\u2000-\u200a\u202f\u3000]+")

# Các ký tự KHÔNG BAO GIỜ có trong tiếng Việt Unicode nhưng xuất hiện dày đặc khi tài liệu
# dùng phông cũ TCVN3 (.VnTime) hoặc VNI: "Kỹ thuật lập trình" -> "Kü thuËt lËp tr×nh".
# Thêm U+FFFD (ký tự thay thế) và vùng riêng U+E000-U+F8FF khi PDF hỏng bảng mã.
_GARBLED = re.compile("[¡¢£¤¥¦¨ª¬®¯µ¶¸¹¼½¾ÄÅÆÇËÎÏÑÖØÛÜÞßäåæçëîïñöøûüþÿ\ufffd\ue000-\uf8ff]")

_BULLET = re.compile(r"^(?:[a-zđ\d]{1,3}[.)]|[-+*•–])\s")
_CODE = re.compile(r"[{};=]|//|->|^#")


def clean_lines(text: str) -> list[str]:
    """Chuẩn hoá Unicode, bỏ ký tự vô hình, gộp khoảng trắng; trả về các dòng có nội dung. O(n)."""
    text = _CONTROL.sub("\n", _INVISIBLE.sub("", fix_unicode(text)))
    lines = (_SPACES.sub(" ", line).strip() for line in text.splitlines())
    return [line for line in lines if line]


def join_wrapped(lines: list[str]) -> str:
    """Nối các dòng bị ngắt do hết chiều rộng trang thành câu liền mạch. O(n).

    Dấu hiệu dòng nối tiếp: bắt đầu bằng chữ thường. Không nối mục liệt kê ("a) ...")
    và dòng mã nguồn, vì giáo trình lập trình có nhiều đoạn mã cần giữ nguyên từng dòng.
    """
    result: list[str] = []
    for line in lines:
        continues = (
            result
            and line[0].islower()
            and not _BULLET.match(line)
            and not _CODE.search(line)
            and not _CODE.search(result[-1])
        )
        if continues:
            result[-1] += " " + line
        else:
            result.append(line)
    return "\n".join(result)


def is_garbled(text: str) -> bool:
    """Văn bản có phải chữ phông cũ hoặc hỏng bảng mã không (trên 3% ký tự lạ). O(n)."""
    visible = sum(not ch.isspace() for ch in text)
    return visible > 0 and len(_GARBLED.findall(text)) / visible > 0.03


def strip_running_lines(pages: list[list[str]]) -> list[list[str]]:
    """Bỏ tiêu đề đầu trang và chân trang lặp lại, ví dụ "Giáo trình KTLT - Trang 12".

    Nếu giữ lại, từ trong tiêu đề xuất hiện ở mọi trang, làm nhiễu xếp hạng tìm kiếm.
    Cách làm: thay mọi dãy số bằng "#", đếm dòng đầu và dòng cuối của các trang; dòng nào
    lặp ở ít nhất 60% số trang thì bỏ. Chỉ áp dụng khi có từ 4 trang trở lên, và
    không bao giờ xoá dòng cuối cùng còn lại của một trang. O(số trang).
    """
    if len(pages) < 4:
        return pages

    def shape(line: str) -> str:
        return re.sub(r"\d+", "#", line.casefold())

    def repeated(index: int) -> set[str]:
        counts = Counter(shape(lines[index]) for lines in pages if lines)
        return {s for s, n in counts.items() if n >= 0.6 * len(pages)}

    headers, footers = repeated(0), repeated(-1)
    result = []
    for lines in pages:
        if len(lines) > 1 and shape(lines[0]) in headers:
            lines = lines[1:]
        if len(lines) > 1 and shape(lines[-1]) in footers:
            lines = lines[:-1]
        result.append(lines)
    return result


def drop_ocr_noise(lines: list[str]) -> list[str]:
    """Bỏ dòng rác OCR hay sinh ra từ vết bẩn, đường kẻ: dưới một nửa là chữ hoặc số.

    Dòng mã nguồn như "}" hay "{" cũng bị bỏ; chấp nhận được vì không ảnh hưởng tìm kiếm.
    """
    return [s for s in lines if 2 * sum(c.isalnum() for c in s) >= len(s.replace(" ", ""))]
