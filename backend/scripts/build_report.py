"""Ghép các chương Markdown trong docs/bao_cao thành một tệp Word.

    .venv\\Scripts\\python.exe scripts\\build_report.py

Chỉ hiểu phần Markdown mà báo cáo dùng: tiêu đề, đoạn văn, danh sách, bảng, khối mã, hình, chữ đậm,
nghiêng, `mã`, liên kết. Số chương được thêm tự động ("## 2. ..." ở chương 5 thành "5.2. ...").
Mở bằng Word lần đầu thì bấm vào mục lục rồi nhấn F9 để hiện số trang.
"""

from __future__ import annotations

import copy
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

SOURCE = Path(__file__).resolve().parents[2] / "docs" / "bao_cao"
OUTPUT = SOURCE / "Bao_cao_Nhom_3.docx"
LOGO = SOURCE / "anh" / "logo.png"
FONT, CODE_FONT = "Times New Roman", "Consolas"
NAVY = RGBColor(0x0F, 0x1C, 0x3A)
TEXT_WIDTH = 16.0  # cm: khổ A4 trừ lề trái 3 cm, lề phải 2 cm
IMAGE_HEIGHT = 8.4  # cm, để hai hình vừa một trang

_INLINE = re.compile(r"\*\*(.+?)\*\*|`(.+?)`|\*(.+?)\*|\[(.+?)\]\((.+?)\)")
_NUMBER = re.compile(r"^(\d+(?:\.\d+)*)\.\s+")


def set_font(target, name: str) -> None:
    target.font.name = name
    fonts = target.element.get_or_add_rPr().get_or_add_rFonts()
    for script in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        fonts.set(qn(script), name)
        fonts.attrib.pop(qn(script + "Theme"), None)  # phông theo chủ đề sẽ lấn phông vừa đặt


def add_field(paragraph, code: str, shown: str = "") -> None:
    """Trường tự tính của Word, như số trang và mục lục."""
    for kind, text in (("begin", None), (None, code), ("separate", None), ("shown", shown), ("end", None)):
        run = paragraph.add_run()
        if kind == "shown":
            run.text = text
        elif kind is None:
            element = OxmlElement("w:instrText")
            element.set(qn("xml:space"), "preserve")
            element.text = text
            run._r.append(element)
        else:
            element = OxmlElement("w:fldChar")
            element.set(qn("w:fldCharType"), kind)
            run._r.append(element)


def shade(properties, color: str) -> None:
    element = OxmlElement("w:shd")
    element.set(qn("w:val"), "clear")
    element.set(qn("w:color"), "auto")
    element.set(qn("w:fill"), color)
    properties.append(element)


class Report:
    def __init__(self) -> None:
        self.doc = Document()
        self.chapter = 0  # 0: phần không đánh số chương (tài liệu tham khảo, phụ lục)
        self.figure = 0
        self._styles()

    def _styles(self) -> None:
        section = self.doc.sections[0]
        section.page_width, section.page_height = Cm(21), Cm(29.7)
        section.left_margin, section.right_margin = Cm(3), Cm(2)
        section.top_margin = section.bottom_margin = Cm(2)
        styles = self.doc.styles
        normal = styles["Normal"]
        set_font(normal, FONT)
        normal.font.size = Pt(13)
        normal.paragraph_format.line_spacing = 1.2
        normal.paragraph_format.space_after = Pt(6)
        for level, size, before in ((1, 18, 0), (2, 15, 14), (3, 13, 10)):
            style = styles[f"Heading {level}"]
            set_font(style, FONT)
            style.font.size, style.font.bold, style.font.italic = Pt(size), True, False
            style.font.color.rgb = NAVY
            style.paragraph_format.space_before, style.paragraph_format.space_after = Pt(before), Pt(6)
            style.paragraph_format.keep_with_next = True
        styles["Heading 1"].paragraph_format.page_break_before = True
        for level in (1, 2):  # dòng của mục lục
            style = styles.add_style(f"toc {level}", WD_STYLE_TYPE.PARAGRAPH, builtin=True)
            style.base_style = normal
            style.font.size, style.font.bold = Pt(12), level == 1
            style.paragraph_format.line_spacing = 1.0
            style.paragraph_format.space_before = Pt(4 if level == 1 else 0)
            style.paragraph_format.space_after = Pt(0)
            style.paragraph_format.left_indent = Cm(0.6 * (level - 1))
            style.paragraph_format.tab_stops.add_tab_stop(
                Cm(TEXT_WIDTH), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS
            )
        caption = styles["Caption"]
        set_font(caption, FONT)
        caption.font.size, caption.font.bold, caption.font.italic = Pt(12), False, True
        caption.font.color.rgb = RGBColor(0, 0, 0)

    # ---------- Trang bìa, mục lục ----------

    def cover(self) -> None:
        def line(text: str, size: int, bold: bool = False, before: int = 0) -> None:
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(before)
            run = p.add_run(text)
            run.font.size, run.bold = Pt(size), bold

        line("[TÊN HỌC VIỆN]", 14, True)
        line("[Khoa, bộ môn]", 13)
        if LOGO.exists():
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(36)
            p.add_run().add_picture(str(LOGO), height=Cm(4))
        line("BÁO CÁO BÀI TẬP LỚN", 20, True, 24)
        line("Học phần: Kỹ thuật lập trình", 14)
        line("NGHIÊN CỨU, XÂY DỰNG THƯ VIỆN HỌC LIỆU SỐ VÀ TRỢ LÝ HỎI ĐÁP HỌC TẬP "
             "PHỤC VỤ CHUYỂN ĐỔI SỐ TRONG ĐÀO TẠO", 16, True, 24)  # fmt: skip
        line("Sản phẩm: Tri Thức Nội", 14)
        line("Nhóm 3", 14, True, 30)
        for name in ("Nguyễn Lê Minh Khoa (nhóm trưởng)", "Ngô Đức Hải", "Trần Vũ Hưng", "Nguyễn Đức Anh"):
            line(name, 13)
        line("Lớp: [...]", 13, before=12)
        line("Giảng viên hướng dẫn: [...]", 13)
        line("[Địa điểm, tháng ... năm ...]", 13, before=40)

    def contents(self) -> None:
        section = self.doc.add_section(WD_SECTION.NEW_PAGE)
        section.footer.is_linked_to_previous = False  # trang bìa không có số trang
        footer = section.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_field(footer, "PAGE")
        title = self.doc.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = title.add_run("MỤC LỤC")
        run.bold, run.font.size = True, Pt(16)
        add_field(self.doc.add_paragraph(), r'TOC \o "1-2" \h \z \u', "Bấm vào đây rồi nhấn F9 để tạo mục lục.")

    # ---------- Các loại nội dung ----------

    def inline(self, paragraph, text: str, size: int | None = None) -> None:
        if self.chapter:
            text = re.sub(r"\bmục (\d+)", rf"mục {self.chapter}.\1", text)
        position = 0
        for match in [*_INLINE.finditer(text), None]:
            plain = text[position : match.start() if match else None]
            if plain:
                paragraph.add_run(plain)
            if match is None:
                break
            bold, code, italic, label, _ = match.groups()
            run = paragraph.add_run(bold or code or italic or label)
            run.bold, run.italic = bool(bold) or None, bool(italic) or None
            if code:
                set_font(run, CODE_FONT)
                run.font.size = Pt((size or 13) - 2)
            position = match.end()
        if size:
            for run in paragraph.runs:
                run.font.size = run.font.size or Pt(size)

    def heading(self, level: int, text: str, chapter: int) -> None:
        if level == 1:
            self.figure = 0
            numbered = not text.startswith(("Tài liệu tham khảo", "Phụ lục"))
            self.chapter = chapter if numbered else 0
            text = f"Chương {chapter}. {text}" if numbered else text
        elif self.chapter:
            text = _NUMBER.sub(rf"{self.chapter}.\1. ", text)
        self.doc.add_heading(text.replace("`", ""), level)

    def paragraph(self, text: str) -> None:
        p = self.doc.add_paragraph()
        if "`" not in text:  # đường dẫn dài không ngắt được, căn đều sẽ kéo giãn cả dòng
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        self.inline(p, text)

    def items(self, lines: list[str], ordered: bool) -> None:
        number = self._restart_numbering() if ordered else None
        for text in lines:
            p = self.doc.add_paragraph(style="List Number" if ordered else "List Bullet")
            p.paragraph_format.space_after = Pt(3)
            if number is not None:
                properties = p._p.get_or_add_pPr().get_or_add_numPr()
                properties.get_or_add_ilvl().val = 0
                properties.get_or_add_numId().val = number
            self.inline(p, text)

    def _restart_numbering(self) -> int:
        """Mỗi danh sách đánh số lại từ 1. Word mặc định đếm tiếp danh sách trước."""
        numbering = self.doc.part.numbering_part.element
        style_id = self.doc.styles["List Number"].element.pPr.numPr.numId.val
        base = next(n for n in numbering.num_lst if n.numId == style_id)
        number = numbering.add_num(base.abstractNumId.val)
        number.add_lvlOverride(ilvl=0).add_startOverride(1)
        return number.numId

    def code(self, lines: list[str]) -> None:
        width = max(map(len, lines), default=0)
        size = 10 if width <= 78 else 9 if width <= 88 else 8
        p = self.doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.keep_together = True
        shade(p._p.get_or_add_pPr(), "F1F4FA")
        for i, line in enumerate(lines):
            run = p.add_run(line)
            set_font(run, CODE_FONT)
            run.font.size = Pt(size)
            if i < len(lines) - 1:
                run.add_break()

    def table(self, rows: list[list[str]]) -> None:
        table = self.doc.add_table(rows=len(rows), cols=len(rows[0]), style="Table Grid")
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        widths = self._widths(rows)
        for r, (row, cells) in enumerate(zip(table.rows, rows, strict=True)):
            properties = row._tr.get_or_add_trPr()
            properties.append(OxmlElement("w:cantSplit"))
            if r == 0:
                properties.append(OxmlElement("w:tblHeader"))  # lặp lại dòng tên cột ở trang sau
            for cell, text, width in zip(row.cells, cells, widths, strict=True):
                cell.width = Cm(width)
                p = cell.paragraphs[0]
                p.paragraph_format.line_spacing = 1.1
                p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(2)
                self.inline(p, text, 12)
                if r == 0:
                    shade(cell._tc.get_or_add_tcPr(), "DCE6FA")
                    p.paragraph_format.keep_with_next = True
                    for run in p.runs:
                        run.bold = True
        gap = self.doc.add_paragraph().paragraph_format  # khoảng hở nhỏ sau bảng
        gap.line_spacing, gap.space_after = Pt(8), Pt(0)

    @staticmethod
    def _widths(rows: list[list[str]]) -> list[float]:
        """Chia bề ngang theo lượng chữ, nhưng cột nào cũng đủ chỗ cho từ dài nhất của nó."""
        columns = [[re.sub(r"[*`]", "", cell) for cell in column] for column in zip(*rows, strict=True)]
        # Từ rất dài (địa chỉ web) thì cho phép ngắt, không để nó chiếm hết chỗ của cột khác
        longest = [max(len(w) for c in column for w in (c.split() or [""])) for column in columns]
        least = [min(length * 0.23 + 0.5, 5.5) for length in longest]
        weight = [sum(map(len, column)) ** 0.8 + 1 for column in columns]
        spare = max(TEXT_WIDTH - sum(least), 0)
        widths = [low + spare * w / sum(weight) for low, w in zip(least, weight, strict=True)]
        return [w * TEXT_WIDTH / sum(widths) for w in widths]

    def image(self, caption: str, path: Path) -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_after = Pt(2)
        picture = p.add_run().add_picture(str(path), width=Cm(TEXT_WIDTH))
        if picture.height > Cm(IMAGE_HEIGHT):
            picture.width = int(picture.width * Cm(IMAGE_HEIGHT) / picture.height)
            picture.height = Cm(IMAGE_HEIGHT)
        self._border(picture)
        self.figure += 1
        p = self.doc.add_paragraph(f"Hình {self.chapter}.{self.figure}. {caption}", style="Caption")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    @staticmethod
    def _border(picture) -> None:
        """Viền xám mảnh: nền ảnh chụp trắng như nền giấy, không có viền thì khó thấy mép."""
        shape = picture._inline.graphic.graphicData.pic.spPr
        line = OxmlElement("a:ln")
        line.set("w", "6350")
        fill, color = OxmlElement("a:solidFill"), OxmlElement("a:srgbClr")
        color.set("val", "B8C2D6")
        fill.append(color)
        line.append(fill)
        shape.append(copy.copy(line))

    # ---------- Đọc Markdown ----------

    def add_file(self, path: Path, chapter: int) -> None:
        lines = path.read_text(encoding="utf-8").splitlines()
        i = 0
        while i < len(lines):
            line = lines[i]
            if not line.strip():
                i += 1
            elif line.startswith("```"):
                end = lines.index("```", i + 1)
                self.code(lines[i + 1 : end])
                i = end + 1
            elif match := re.match(r"(#+) (.+)", line):
                self.heading(len(match[1]), match[2], chapter)
                i += 1
            elif match := re.match(r"!\[(.+)\]\((.+)\)$", line):
                self.image(match[1], path.parent / match[2])
                i += 1
            elif line.startswith("|"):
                end = self._run_of(lines, i, r"\|")
                rows = [[c.strip() for c in row.strip().strip("|").split("|")] for row in lines[i:end]]
                self.table([rows[0], *rows[2:]])  # dòng thứ hai chỉ là gạch ngang
                i = end
            elif match := re.match(r"- |\d+\. ", line):
                ordered = match[0] != "- "
                pattern = r"\d+\. " if ordered else r"- "
                end = self._run_of(lines, i, pattern)
                self.items([re.sub(f"^{pattern}", "", item) for item in lines[i:end]], ordered)
                i = end
            else:
                self.paragraph(line.removeprefix("> "))
                i += 1

    @staticmethod
    def _run_of(lines: list[str], start: int, pattern: str) -> int:
        end = start
        while end < len(lines) and re.match(pattern, lines[end]):
            end += 1
        return end


def main() -> None:
    report = Report()
    report.cover()
    report.contents()
    for path in sorted(SOURCE.glob("[0-9][0-9]_*.md")):
        report.add_file(path, int(path.name[:2]))
    report.doc.core_properties.title = "Báo cáo bài tập lớn: Tri Thức Nội"
    report.doc.core_properties.author = "Nhóm 3"
    report.doc.save(OUTPUT)
    print(f"Đã ghi {OUTPUT}")


if __name__ == "__main__":
    main()
