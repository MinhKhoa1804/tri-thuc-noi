"""Trích xuất văn bản theo trang từ PDF / DOCX / PPTX; trang scan thì chạy OCR.

Người trình bày: Ngô Đức Hải. Giải thích: docs/giai_thich/ingest.md

Thư viện chỉ dùng để ĐỌC tệp (PyMuPDF, python-docx, python-pptx, Tesseract).
Nhóm tự viết: phát hiện trang scan và phông cũ, làm sạch, nối dòng, chia trang DOCX.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import docx
import pptx
import pymupdf
from docx.table import Table
from PIL import Image
from pptx.enum.shapes import MSO_SHAPE_TYPE, PP_PLACEHOLDER

from app.contracts import Page
from app.core.config import settings
from app.modules.ingest import ocr
from app.modules.ingest.cleaning import clean_lines, is_garbled, join_wrapped, strip_running_lines
from app.modules.ingest.preview import PDF_LOCK

DOCX_PAGE_CHARS = 3000
MIN_TEXT = 30  # ít chữ hơn mức này coi như trang không có lớp văn bản
_MAX_PIXELS = 5000  # cạnh dài tối đa của ảnh OCR, tránh hết bộ nhớ với khổ giấy lớn

_LEGACY_FONT = (
    "Tài liệu dùng phông chữ cũ (TCVN3 hoặc VNI) nên không đọc được. "
    "Hãy chuyển sang phông Unicode, hoặc xuất ra PDF rồi tải lên lại"
)


class ExtractError(ValueError):
    """Lỗi có thể giải thích cho người dùng bằng một câu."""


class Cancelled(Exception):
    """Máy chủ đang tắt, dừng giữa chừng."""


def extract(
    path: Path, version_id: int, should_stop: Callable[[], bool] = lambda: False
) -> list[Page]:
    """Đọc tệp và trả về danh sách trang, page_no từ 1.

    - PDF: mỗi trang PDF là một Page.
    - PPTX: mỗi slide là một Page, gồm cả ghi chú.
    - DOCX: Word không lưu số trang, nên cắt thành khối khoảng 3000 ký tự, mỗi khối một Page.
      Cách này chỉ dùng khi máy chủ không có Word để đổi sang PDF (xem office.py).

    Trang trống vẫn được giữ lại để số trang khớp với tệp gốc.
    """
    readers = {".pdf": _read_pdf, ".docx": _read_docx, ".pptx": _read_pptx}
    reader = readers.get(path.suffix.lower())
    if reader is None:
        raise ExtractError("Định dạng tệp không được hỗ trợ")
    try:
        pages = reader(path, should_stop)
    except (ExtractError, Cancelled, ocr.OcrUnavailable):
        raise
    except Exception as exc:  # các thư viện đọc tệp ném đủ loại lỗi khi tệp hỏng
        raise ExtractError("Tệp bị hỏng hoặc không đọc được") from exc
    return [Page(version_id, no, text, from_ocr) for no, (text, from_ocr) in enumerate(pages, 1)]


# ---------- PDF ----------


def restore_spaces(chars: list[tuple[str, float, float]], size: float) -> str:
    """Ghép các chữ của một dòng, thêm dấu cách ở chỗ PDF chỉ chừa khoảng trống. O(số chữ).

    `chars` là (chữ, mép trái, mép phải), `size` là cỡ chữ. Nhiều PDF (nhất là xuất từ LaTeX) không ghi
    ký tự dấu cách. PyMuPDF tự đoán được phần lớn, nhưng bỏ sót sau các chữ như "ộ", "ớ", "ủ", khiến
    "bộ nhớ của" thành "bộnhớcủa". Dấu cách rộng khoảng 0,25 cỡ chữ, còn khe giữa hai chữ trong
    một từ gần bằng 0, nên lấy ngưỡng 0,15.
    """
    missing = [
        right[1] - left[2] > 0.15 * size and not left[0].isspace() and not right[0].isspace()
        for left, right in zip(chars, chars[1:], strict=False)
    ]
    # Tiêu đề giãn chữ ("C H Ư Ơ N G") có khe rộng ở khắp nơi, đó không phải ranh giới từ
    if sum(missing) * 2 > len(missing):
        missing = [False] * len(missing)
    missing.append(False)  # sau chữ cuối dòng không thêm gì
    return "".join(char[0] + (" " if gap else "") for char, gap in zip(chars, missing, strict=False))


def reading_order(blocks: list[dict]) -> list[dict]:
    """Xếp các khối chữ từ trên xuống, nếu trang chỉ có một cột. O(b log b) với b khối.

    PDF lưu chữ theo thứ tự vẽ, không theo thứ tự đọc: trình duyệt thường vẽ mọi tiêu đề sau cùng,
    khiến chúng dồn xuống cuối trang. Trang có hai khối nằm cạnh nhau (chia cột, bảng) thì giữ nguyên
    thứ tự trong tệp, vì xếp theo chiều dọc sẽ trộn lẫn các cột.
    """
    ordered = sorted(blocks, key=lambda block: block["bbox"][1])
    bottom = float("-inf")
    for block in ordered:
        _, top, _, end = block["bbox"]
        if bottom - top > 0.5 * (end - top):  # hơn nửa khối nằm ngang hàng với khối phía trên
            return blocks
        bottom = max(bottom, end)
    return ordered


def _page_text(page: pymupdf.Page) -> str:
    """Như page.get_text(), nhưng không mất dấu cách và đúng thứ tự đọc."""
    result = []
    for block in reading_order(page.get_text("rawdict", flags=pymupdf.TEXTFLAGS_TEXT)["blocks"]):
        for line in block.get("lines", ()):
            chars = [
                (char["c"], char["bbox"][0], char["bbox"][2]) for span in line["spans"] for char in span["chars"]
            ]
            if line["dir"] == (1.0, 0.0) and chars:
                result.append(restore_spaces(chars, max(span["size"] for span in line["spans"])))
            else:  # chữ xoay dọc: giữ nguyên
                result.append("".join(char[0] for char in chars))
    return "".join(line + "\n" for line in result)


def _needs_ocr(page: pymupdf.Page, text: str) -> bool:
    """Trang có phải nhận dạng bằng ảnh không.

    1. Lớp văn bản hỏng hoặc dùng phông cũ: hình vẫn đúng, nên đọc từ hình.
    2. Gần như không có chữ mà lại có ảnh hoặc nét vẽ: trang scan. (Trang trắng thì bỏ qua.)
    3. Có ít chữ (số trang, dấu bản quyền) đè lên một ảnh lớn: cũng là trang scan.
    """
    if is_garbled(text):
        return True
    length = len(text.strip())
    if length >= 200:
        return False
    image_area = sum(abs(pymupdf.Rect(i["bbox"]) & page.rect) for i in page.get_image_info())
    if length < MIN_TEXT:
        return image_area > 0 or bool(page.get_drawings())
    return image_area >= 0.5 * abs(page.rect)


def _render(page: pymupdf.Page) -> Image.Image:
    longest = max(page.rect.width, page.rect.height) / 72  # inch
    dpi = int(min(settings.ocr_dpi, _MAX_PIXELS / longest))
    pixmap = page.get_pixmap(dpi=dpi, colorspace="gray", alpha=False)
    return Image.frombytes("L", (pixmap.width, pixmap.height), pixmap.samples)


def _read_pdf(path: Path, should_stop: Callable[[], bool]) -> list[tuple[str, bool]]:
    with PDF_LOCK:
        document = pymupdf.open(path)
        locked, total = document.needs_pass, document.page_count
    try:
        if locked:
            raise ExtractError("PDF có mật khẩu, hãy gỡ mật khẩu rồi tải lên lại")
        lines: list[list[str]] = []
        scanned: list[int] = []
        for index in range(total):
            if should_stop():
                raise Cancelled
            # Chỉ giữ khoá trong một trang, để người đang đọc tài liệu khác không phải chờ
            with PDF_LOCK:
                page = document[index]
                text = _page_text(page)
                if _needs_ocr(page, text):
                    scanned.append(index)
                page = None
            lines.append(clean_lines(text))

        # PyMuPDF không an toàn khi dùng nhiều luồng, nên vẽ trang ở luồng này và chỉ đưa phần
        # OCR (tốn thời gian nhất) sang luồng khác. Làm theo lô để không giữ mọi ảnh trong RAM.
        with ThreadPoolExecutor(settings.ocr_workers) as pool:
            for start in range(0, len(scanned), settings.ocr_workers):
                if should_stop():
                    raise Cancelled
                batch = scanned[start : start + settings.ocr_workers]
                images = []
                for i in batch:
                    with PDF_LOCK:
                        images.append(_render(document[i]))
                for index, found in zip(batch, pool.map(ocr.read_image, images), strict=True):
                    lines[index] = found
    finally:
        with PDF_LOCK:
            document.close()

    # Hai lượt, vì chân trang thường có hai dòng (tên giáo trình và số trang)
    lines = strip_running_lines(strip_running_lines(lines))
    ocr_pages = set(scanned)
    return [
        (join_wrapped(page_lines), index in ocr_pages)
        for index, page_lines in enumerate(lines)
    ]


# ---------- DOCX ----------


def _table_rows(table: Table) -> Iterator[str]:
    for row in table.rows:
        # Ô gộp xuất hiện nhiều lần trong row.cells, chỉ lấy một lần
        cells = {id(cell._tc): " ".join(clean_lines(cell.text)) for cell in row.cells}
        yield " | ".join(text for text in cells.values() if text)


def split_blocks(paragraphs: list[str], size: int) -> list[str]:
    """Gom các đoạn văn liên tiếp thành khối không quá `size` ký tự, theo kiểu tham lam. O(n).

    Không cắt giữa đoạn văn, trừ khi riêng một đoạn đã dài hơn `size`: khi đó cắt ở cuối câu
    gần nhất, không có thì cắt ở khoảng trắng.
    """
    pieces: list[str] = []
    for text in paragraphs:
        while len(text) > size:
            window = text[:size]
            ends = [m.end() for m in re.finditer(r"[.!?;]\s", window)]
            cut = ends[-1] if ends and ends[-1] > size // 2 else window.rfind(" ") + 1 or size
            pieces.append(text[:cut].strip())
            text = text[cut:]
        if text.strip():
            pieces.append(text.strip())

    blocks: list[str] = []
    for piece in pieces:
        if blocks and len(blocks[-1]) + 1 + len(piece) <= size:
            blocks[-1] += "\n" + piece
        else:
            blocks.append(piece)
    return blocks


def _read_docx(path: Path, should_stop: Callable[[], bool]) -> list[tuple[str, bool]]:
    document = docx.Document(str(path))
    paragraphs: list[str] = []
    for item in document.iter_inner_content():  # đoạn văn và bảng, đúng thứ tự trong tài liệu
        if isinstance(item, Table):
            paragraphs += [row for row in _table_rows(item) if row]
        else:
            paragraphs += clean_lines(item.text)
    text = "\n".join(paragraphs)
    if is_garbled(text):
        raise ExtractError(_LEGACY_FONT)
    if len(text) >= MIN_TEXT:
        return [(block, False) for block in split_blocks(paragraphs, DOCX_PAGE_CHARS)]

    # Tệp Word chỉ chứa ảnh chụp trang giấy: mỗi ảnh là một trang
    pages = []
    for blip in document.element.body.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}blip"):
        if should_stop():
            raise Cancelled
        part = document.part.related_parts.get(blip.embed)
        if part is not None:
            pages.append((join_wrapped(ocr.read_image_bytes(part.blob)), True))
    return pages or [(text, False)]


# ---------- PPTX ----------

_SLIDE_FURNITURE = {
    PP_PLACEHOLDER.SLIDE_NUMBER,
    PP_PLACEHOLDER.DATE,
    PP_PLACEHOLDER.FOOTER,
    PP_PLACEHOLDER.HEADER,
}


def _flatten(shapes) -> list:
    """Mở các nhóm hình lồng nhau, sắp theo thứ tự đọc: trên xuống dưới, trái sang phải."""
    result = []
    for shape in sorted(shapes, key=lambda s: (s.top or 0, s.left or 0)):
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            result += _flatten(shape.shapes)
        elif not (shape.is_placeholder and shape.placeholder_format.type in _SLIDE_FURNITURE):
            result.append(shape)
    return result


def _picture_data(shape) -> list[bytes]:
    try:
        return [shape.image.blob]
    except (AttributeError, ValueError):  # không phải ảnh, hoặc ảnh chỉ là liên kết ra ngoài
        return []


def _read_pptx(path: Path, should_stop: Callable[[], bool]) -> list[tuple[str, bool]]:
    pages = []
    for slide in pptx.Presentation(str(path)).slides:
        if should_stop():
            raise Cancelled
        lines: list[str] = []
        pictures: list[bytes] = []
        for shape in _flatten(slide.shapes):
            if shape.has_text_frame:
                lines += clean_lines(shape.text_frame.text)
            elif getattr(shape, "has_table", False) and shape.has_table:
                for row in shape.table.rows:
                    cells = (" ".join(clean_lines(cell.text)) for cell in row.cells)
                    lines.append(" | ".join(text for text in cells if text))
            else:
                pictures += _picture_data(shape)

        used_ocr = len("".join(lines)) < MIN_TEXT and bool(pictures)
        if used_ocr:  # slide là ảnh chụp
            for data in pictures:
                lines += ocr.read_image_bytes(data)
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = clean_lines(slide.notes_slide.notes_text_frame.text)
            if notes:
                lines += ["Ghi chú:", *notes]
        pages.append(("\n".join(line for line in lines if line), used_ocr))
    if is_garbled("\n".join(text for text, _ in pages)):
        raise ExtractError(_LEGACY_FONT)
    return pages
