"""Test đọc tệp, OCR, xử lý nền và API ingest. Mọi tệp mẫu đều được tạo ngay trong test."""

import io
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from difflib import SequenceMatcher

import docx
import pptx
import pymupdf
import pytest
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.modules.ingest import extract as extract_module
from app.modules.ingest import jobs, ocr, office, preview, service
from app.modules.ingest.cleaning import (
    clean_lines,
    drop_ocr_noise,
    is_garbled,
    join_wrapped,
    strip_running_lines,
)
from app.modules.ingest.extract import ExtractError, extract, reading_order, restore_spaces, split_blocks
from app.modules.ingest.ocr import OcrUnavailable
from app.modules.library import storage
from app.modules.library.models import Course, Document, DocumentAccess, DocumentVersion, PageText
from tests.test_library import Api

SENTENCE = "Thuật toán sắp xếp nhanh chọn một phần tử làm chốt rồi phân hoạch mảng."
TCVN3 = "Kü thuËt lËp tr×nh lµ m«n häc c¬ së cña ngµnh c«ng nghÖ th«ng tin."


def _has_tesseract() -> bool:
    try:
        ocr._setup()
    except OcrUnavailable:
        return False
    return True


needs_tesseract = pytest.mark.skipif(not _has_tesseract(), reason="Máy chưa cài Tesseract tiếng Việt")


def pdf_page(document, text):
    page = document.new_page()
    if text:
        page.insert_htmlbox(pymupdf.Rect(50, 50, 545, 790), f"<p style='font-size:14pt'>{text}</p>")
    return page


def scan_png(text=SENTENCE, dpi=200) -> bytes:
    with pymupdf.open() as document:
        return pdf_page(document, text).get_pixmap(dpi=dpi).tobytes("png")


def save_pdf(path, build, **options):
    with pymupdf.open() as document:
        build(document)
        document.save(path, **options)
    return path


# ---------- Làm sạch ----------


def test_clean_lines_removes_invisible_characters():
    assert clean_lines("Kỹ\u00adthuật\u200b \u00a0 lập\n\n \x0ctrình") == ["Kỹthuật lập", "trình"]


def test_join_wrapped_keeps_lists_and_code():
    lines = ["Con trỏ là biến lưu", "địa chỉ ô nhớ.", "a) khai báo", "int main() {", "return 0;"]
    assert join_wrapped(lines).split("\n") == [
        "Con trỏ là biến lưu địa chỉ ô nhớ.",
        "a) khai báo",
        "int main() {",
        "return 0;",
    ]


def test_is_garbled():
    assert is_garbled(TCVN3)
    assert is_garbled("Kyõ thuaät laäp trình laø moân hoïc cô sôû")  # VNI
    assert not is_garbled(SENTENCE)
    assert not is_garbled("• Độ phức tạp: 2 × n ÷ 3 « trích dẫn » © 2026")
    assert not is_garbled("")


def test_running_header_and_footer_are_removed():
    pages = [["Giáo trình KTLT", f"Nội dung {c}", f"Trang {i}"] for i, c in enumerate("abcde", 1)]
    assert strip_running_lines(pages) == [[f"Nội dung {c}"] for c in "abcde"]
    assert strip_running_lines(pages[:3]) == pages[:3]  # quá ít trang để kết luận


def test_running_line_filter_never_empties_a_page():
    pages = [["Cùng một dòng"] for _ in range(5)]
    assert strip_running_lines(pages) == pages


def test_drop_ocr_noise():
    assert drop_ocr_noise(["Chương 1", "— | ~ .", "O(n)"]) == ["Chương 1", "O(n)"]


def test_split_blocks():
    blocks = split_blocks(["a" * 40, "b" * 40, "c" * 40], 100)
    assert [len(b) for b in blocks] == [81, 40]
    long = split_blocks(["Câu này dài vừa phải. " * 50], 100)
    assert all(len(b) <= 100 and b.endswith(".") for b in long)
    assert split_blocks(["x" * 250], 100) == ["x" * 100, "x" * 100, "x" * 50]
    assert split_blocks([], 100) == []


# ---------- PDF ----------


def test_pdf_pages_keep_their_numbers(tmp_path):
    def build(d):
        for text in (SENTENCE, "", "Danh sách liên kết gồm các nút nối với nhau."):
            pdf_page(d, text)

    pages = extract(save_pdf(tmp_path / "a.pdf", build), version_id=7)
    assert [(p.version_id, p.page_no, p.from_ocr) for p in pages] == [(7, i, False) for i in (1, 2, 3)]
    assert " ".join(pages[0].text.split()) == SENTENCE
    assert pages[1].text == ""  # trang trắng: giữ số trang, không OCR


def test_missing_spaces_are_restored():
    def line(text, gap):
        """Mỗi chữ rộng 5; dấu "_" là chỗ PDF chừa khoảng trống mà không ghi dấu cách."""
        chars, x = [], 0.0
        for char in text:
            if char == "_":
                x += gap
            else:
                chars.append((char, x, x + 5))
                x += 5
        return chars

    assert restore_spaces(line("bộ_nhớ_của máy", 2.6), 10) == "bộ nhớ của máy"
    assert restore_spaces(line("bộ_nhớ", 0.3), 10) == "bộnhớ"  # khe nhỏ giữa hai chữ thì không phải dấu cách
    assert restore_spaces(line("C_H_Ư_Ơ_N_G", 4), 10) == "CHƯƠNG"
    assert restore_spaces([], 10) == ""


def test_headings_drawn_last_return_to_their_place():
    def names(*blocks):
        return [b["name"] for b in reading_order([{"name": name, "bbox": box} for name, box in blocks])]

    one_column = [("đoạn 1", (0, 40, 500, 90)), ("đoạn 2", (0, 140, 500, 190)), ("tiêu đề 2", (0, 110, 200, 135))]
    assert names(*one_column) == ["đoạn 1", "tiêu đề 2", "đoạn 2"]
    two_columns = [("trái 1", (0, 0, 90, 50)), ("trái 2", (0, 60, 90, 99)), ("phải 1", (100, 0, 190, 50))]
    assert names(*two_columns) == ["trái 1", "trái 2", "phải 1"]


def test_scanned_and_garbled_pages_go_to_ocr(tmp_path, monkeypatch):
    monkeypatch.setattr(ocr, "read_image", lambda image: [f"anh {image.width > 1000}"])

    def build(d):
        pdf_page(d, SENTENCE)
        d.new_page().insert_image(pymupdf.Rect(0, 0, 595, 842), stream=scan_png())
        pdf_page(d, TCVN3)
        page = d.new_page()  # ảnh quét kèm dòng chữ ngắn có sẵn
        page.insert_image(pymupdf.Rect(0, 0, 595, 842), stream=scan_png())
        page.insert_text((50, 800), "Thu vien so - tai lieu luu hanh noi bo")

    pages = extract(save_pdf(tmp_path / "a.pdf", build), 1)
    assert [p.from_ocr for p in pages] == [False, True, True, True]
    assert pages[1].text == "anh True"


@needs_tesseract
def test_real_ocr_reads_vietnamese(tmp_path):
    topics = ["Con trỏ và địa chỉ.", "Đệ quy có điều kiện dừng.", "Hàng đợi vào trước ra trước.", "Cây nhị phân."]

    def build(d):
        for topic in topics:
            image = scan_png(f"{topic} {SENTENCE}")
            d.new_page().insert_image(pymupdf.Rect(0, 0, 595, 842), stream=image)

    pages = extract(save_pdf(tmp_path / "scan.pdf", build), 1)
    assert [p.page_no for p in pages] == [1, 2, 3, 4]
    for page, topic in zip(pages, topics, strict=True):
        assert page.from_ocr
        # OCR có thể sai một vài dấu nên so độ giống nhau, không đòi trùng khít
        found = " ".join(page.text.split())
        assert SequenceMatcher(None, found, f"{topic} {SENTENCE}").ratio() >= 0.97


def test_password_and_broken_files(tmp_path):
    locked = save_pdf(
        tmp_path / "khoa.pdf",
        lambda d: pdf_page(d, SENTENCE),
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        user_pw="123",
    )
    with pytest.raises(ExtractError, match="mật khẩu"):
        extract(locked, 1)
    for name in ("hong.pdf", "hong.docx", "hong.pptx", "la.txt"):
        (tmp_path / name).write_bytes(b"%PDF- hong")
        with pytest.raises(ExtractError):
            extract(tmp_path / name, 1)


# ---------- DOCX, PPTX ----------


def test_docx_keeps_order_and_reads_tables(tmp_path):
    document = docx.Document()
    document.add_heading("Chương 1", 1)
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).merge(table.cell(0, 1)).text = "Độ phức tạp"
    table.cell(1, 0).text, table.cell(1, 1).text = "Quicksort", "O(n log n)"
    document.add_paragraph(SENTENCE)
    document.save(tmp_path / "a.docx")
    (page,) = extract(tmp_path / "a.docx", 1)
    assert page.text.split("\n") == ["Chương 1", "Độ phức tạp", "Quicksort | O(n log n)", SENTENCE]


def test_long_docx_is_split_into_blocks(tmp_path):
    document = docx.Document()
    for _ in range(100):
        document.add_paragraph(SENTENCE)
    document.save(tmp_path / "a.docx")
    pages = extract(tmp_path / "a.docx", 1)
    assert len(pages) == 3 and all(len(p.text) <= 3000 for p in pages)
    assert sum(p.text.count(SENTENCE) for p in pages) == 100


def test_docx_with_legacy_font_is_explained(tmp_path):
    document = docx.Document()
    document.add_paragraph(TCVN3)
    document.save(tmp_path / "a.docx")
    with pytest.raises(ExtractError, match="phông chữ cũ"):
        extract(tmp_path / "a.docx", 1)


def test_pptx_reads_slides_notes_tables_groups(tmp_path):
    deck = pptx.Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[5])
    slide.shapes.title.text = "Sắp xếp"
    inch = pptx.util.Inches
    group = slide.shapes.add_group_shape()
    group.shapes.add_textbox(inch(1), inch(2), inch(3), inch(1)).text_frame.text = "Trong nhóm"
    table = slide.shapes.add_table(1, 2, inch(1), inch(4), inch(4), inch(1)).table
    table.cell(0, 0).text, table.cell(0, 1).text = "Tốt nhất", "O(n)"
    slide.notes_slide.notes_text_frame.text = "Nhấn mạnh chốt"
    deck.slides.add_slide(deck.slide_layouts[6])
    deck.save(tmp_path / "a.pptx")
    pages = extract(tmp_path / "a.pptx", 1)
    assert pages[0].text.split("\n") == ["Sắp xếp", "Trong nhóm", "Tốt nhất | O(n)", "Ghi chú:", "Nhấn mạnh chốt"]
    assert (pages[1].page_no, pages[1].text) == (2, "")


@needs_tesseract
def test_images_inside_office_files(tmp_path):
    picture = io.BytesIO()
    Image.open(io.BytesIO(scan_png())).crop((0, 0, 1654, 700)).save(picture, "png")
    document = docx.Document()
    document.add_picture(picture, width=docx.shared.Inches(6))
    document.save(tmp_path / "a.docx")
    deck = pptx.Presentation()
    deck.slides.add_slide(deck.slide_layouts[6]).shapes.add_picture(picture, 0, 0)
    deck.save(tmp_path / "a.pptx")
    for name in ("a.docx", "a.pptx"):
        (page,) = extract(tmp_path / name, 1)
        assert page.from_ocr and "sắp xếp nhanh" in page.text


# ---------- Xử lý nền ----------


@pytest.fixture
def version(client, db, users, tmp_path):
    """Phiên bản PDF hai trang đang chờ xử lý, học viên chỉ được xem."""
    course = Course(code="KTLT", name="Kỹ thuật lập trình")
    db.add(course)
    db.flush()
    document = Document(
        course_id=course.id, title="T", author="A", kind="slide", license_note="L",
        created_by=users["lecturer"].id,
    )
    db.add(document)
    db.flush()
    save_pdf(tmp_path / "v.pdf", lambda d: [pdf_page(d, SENTENCE), pdf_page(d, "Trang hai. " + SENTENCE)])
    row = DocumentVersion(
        document_id=document.id, version_no=1, file_path="v.pdf", file_type="pdf", sha256="x",
        status="pending", uploaded_by=users["lecturer"].id,
    )
    db.add_all([row, DocumentAccess(document_id=document.id, role="student", can_view=True)])
    db.flush()
    document.current_version_id = row.id
    db.commit()
    return row


def run(db, version, **kwargs):
    service.process_version(version.id, sessionmaker(bind=db.get_bind()), **kwargs)
    db.expire_all()


def page_count(db):
    return len(db.scalars(select(PageText)).all())


def test_process_then_read_pages(db, version, client, users):
    lecturer, student = Api(client, users["lecturer"]), Api(client, users["student"])
    url = f"/ingest/versions/{version.id}"
    assert student("GET", f"{url}/pages/1").status_code == 404
    run(db, version)
    assert lecturer("GET", f"{url}/status").json() == {
        "status": "ready", "pages": 2, "ocr_pages": 0, "error": None,
    }
    body = student("GET", f"{url}/pages/2").json()
    assert body["text"].startswith("Trang hai.") and body["total_pages"] == 2
    assert student("GET", f"{url}/pages/3").status_code == 404
    assert student("GET", f"{url}/status").status_code == 403
    assert student("POST", f"{url}/reprocess").status_code == 403


def test_pages_are_hidden_without_view_permission(db, version, client, users):
    run(db, version)
    for rule in db.scalars(select(DocumentAccess)):
        db.delete(rule)
    db.commit()
    assert Api(client, users["student"])("GET", f"/ingest/versions/{version.id}/pages/1").status_code == 404


def test_failure_is_recorded_then_reprocess(db, version, client, users, tmp_path):
    good = (tmp_path / "v.pdf").read_bytes()
    (tmp_path / "v.pdf").write_bytes(b"%PDF- hong")
    run(db, version)
    assert version.status == "failed" and "hỏng" in version.error

    (tmp_path / "v.pdf").write_bytes(good)
    lecturer, url = Api(client, users["lecturer"]), f"/ingest/versions/{version.id}/reprocess"
    assert lecturer("POST", url).status_code == 202
    assert lecturer("POST", url).status_code == 409  # đang chờ rồi
    run(db, version)
    assert (version.status, version.error, page_count(db)) == ("ready", None, 2)

    lecturer("POST", url)
    run(db, version)
    assert page_count(db) == 2  # xử lý lại không nhân đôi


def test_file_without_any_text_fails(db, version, tmp_path):
    save_pdf(tmp_path / "v.pdf", lambda d: d.new_page())
    run(db, version)
    assert version.status == "failed" and page_count(db) == 0


def test_missing_tesseract_is_explained(db, version, tmp_path, monkeypatch):
    def unavailable(_):
        raise OcrUnavailable("Máy chủ chưa cài Tesseract")

    monkeypatch.setattr(ocr, "read_image", unavailable)
    save_pdf(tmp_path / "v.pdf", lambda d: d.new_page().insert_image((0, 0, 595, 842), stream=scan_png()))
    run(db, version)
    assert version.status == "failed" and "Tesseract" in version.error


def test_unexpected_error_does_not_leak_details(db, version, monkeypatch):
    def crash(*_):
        raise RuntimeError("bí mật nội bộ")

    monkeypatch.setattr(service, "extract", crash)
    run(db, version)
    assert version.status == "failed" and "bí mật" not in version.error


def test_interrupted_job_resumes_after_restart(db, version):
    run(db, version, should_stop=lambda: True)
    assert version.status == "processing"
    assert service.unfinished_versions(db) == [version.id]
    run(db, version)
    assert version.status == "ready"
    assert service.unfinished_versions(db) == []


def test_document_deleted_while_processing(db, version, client, users, monkeypatch):
    def delete_midway(*args):
        assert Api(client, users["lecturer"])("DELETE", f"/documents/{version.document_id}").status_code == 204
        return [extract_module.Page(args[1], 1, "chữ")]

    monkeypatch.setattr(service, "extract", delete_midway)
    service.process_version(version.id, sessionmaker(bind=db.get_bind()))
    assert page_count(db) == 0


def test_new_document_reusing_the_id_gets_nothing_from_the_deleted_one(
    db, version, client, users, monkeypatch, search_index
):
    """SQLite cấp lại số của phiên bản vừa xoá cho tệp tải lên sau, nên phải nhận ra đúng tệp đang xử lý."""
    version_id, document_id = version.id, version.document_id
    course_id, owner = version.document.course_id, users["lecturer"].id

    def replace_midway(*args):
        assert Api(client, users["lecturer"])("DELETE", f"/documents/{document_id}").status_code == 204
        db.expire_all()
        other = Document(
            course_id=course_id, title="B", author="B", kind="slide", license_note="L", created_by=owner
        )
        db.add(other)
        db.flush()
        row = DocumentVersion(
            document_id=other.id, version_no=1, file_path="b.pdf", file_type="pdf", sha256="y",
            status="pending", uploaded_by=owner,
        )
        db.add(row)
        db.flush()
        other.current_version_id = row.id
        db.commit()
        assert row.id == version_id
        return [extract_module.Page(version_id, 1, "Nội dung của tài liệu cũ")]

    monkeypatch.setattr(service, "extract", replace_midway)
    service.process_version(version_id, sessionmaker(bind=db.get_bind()))
    db.expire_all()
    assert db.get(DocumentVersion, version_id).status == "pending"  # vẫn chờ đến lượt
    assert page_count(db) == 0 and search_index.version_ids() == set()

    monkeypatch.setattr(service, "extract", lambda *args: [extract_module.Page(version_id, 1, "Tài liệu mới")])
    service.process_version(version_id, sessionmaker(bind=db.get_bind()))
    db.expire_all()
    assert db.get(DocumentVersion, version_id).status == "ready"
    assert [page.text for page in db.scalars(select(PageText))] == ["Tài liệu mới"]


def test_upload_enqueues_processing(client, db, users, monkeypatch, tmp_path):
    queued = []
    monkeypatch.setattr(jobs, "enqueue", queued.append)
    db.add(Course(id=5, code="C", name="C"))
    db.commit()
    lecturer = Api(client, users["lecturer"])
    doc = lecturer.upload(5).json()
    newer = lecturer.new_version(doc["id"], b"%PDF- ban hai").json()
    assert queued == [doc["current_version"]["id"], newer["current_version"]["id"]]
    assert storage.settings.storage_dir == tmp_path


def test_processed_file_is_searchable(db, version, client, users, tmp_path, monkeypatch):
    student = Api(client, users["student"])
    run(db, version)
    (first, second) = student("GET", "/search?q=phan hoach mang").json()
    assert {first["page_no"], second["page_no"]} == {1, 2} and first["version_id"] == version.id

    save_pdf(tmp_path / "v.pdf", lambda d: pdf_page(d, "Nội dung đã thay bằng đồ thị có hướng."))
    Api(client, users["lecturer"])("POST", f"/ingest/versions/{version.id}/reprocess")
    assert student("GET", "/search?q=phan hoach mang").json() == []
    run(db, version)
    assert student("GET", "/search?q=phan hoach mang").json() == []
    assert len(student("GET", "/search?q=do thi").json()) == 1


# ---------- Trang giống bản gốc ----------


def image_size(response):
    return Image.open(io.BytesIO(response.content)).size


def test_page_image_follows_view_permission(db, version, client, users):
    run(db, version)
    lecturer, student = Api(client, users["lecturer"]), Api(client, users["student"])
    url = f"/ingest/versions/{version.id}/pages"
    assert student("GET", f"{url}/1").json()["has_image"] is True
    image = student("GET", f"{url}/1/image")  # chỉ được xem, không được tải, vẫn đọc được trang
    assert image.headers["content-type"] == "image/png" and image.headers["cache-control"] == "no-store"
    assert image_size(image)[0] == 1400
    assert student("GET", f"{url}/2/image").content != image.content
    assert student("GET", f"{url}/3/image").status_code == 404
    for rule in db.scalars(select(DocumentAccess)):
        db.delete(rule)
    db.commit()
    assert student("GET", f"{url}/1/image").status_code == 404
    assert lecturer("GET", f"{url}/1/image").status_code == 200
    assert client.get(f"/api{url}/1/image").status_code == 401


@pytest.fixture
def word_version(db, version, tmp_path):
    """Đổi phiên bản mẫu thành tệp DOCX."""
    document = docx.Document()
    document.add_paragraph("Nội dung lấy từ tệp Word. " + SENTENCE)
    document.save(tmp_path / "v.docx")
    version.file_path, version.file_type = "v.docx", "docx"
    db.commit()
    return version


def fake_word(monkeypatch, build):
    """Thay Word bằng hàm tự tạo PDF, để test chạy được trên máy không có Office."""
    calls = []

    def convert(source, target, should_stop):
        calls.append(source)
        return bool(save_pdf(target, build))

    monkeypatch.setattr(office, "settings", replace(office.settings, office_preview=True))
    monkeypatch.setattr(office.sys, "platform", "win32")
    monkeypatch.setattr(office, "_run_office", convert)
    return calls


def test_docx_uses_real_pages_of_the_converted_pdf(db, word_version, client, users, monkeypatch, tmp_path):
    calls = fake_word(monkeypatch, lambda d: [pdf_page(d, f"Trang Word số {n}. {SENTENCE}") for n in (1, 2, 3)])
    run(db, word_version)
    lecturer, url = Api(client, users["lecturer"]), f"/ingest/versions/{word_version.id}"
    page = lecturer("GET", f"{url}/pages/3").json()
    assert page["text"].startswith("Trang Word số 3") and page["total_pages"] == 3 and page["has_image"]
    assert lecturer("GET", f"{url}/pages/3/image").status_code == 200

    lecturer("POST", f"{url}/reprocess")
    run(db, word_version)
    assert len(calls) == 1  # xử lý lại thì dùng lại bản PDF đã có

    assert lecturer("DELETE", f"/documents/{word_version.document_id}").status_code == 204
    assert not list(tmp_path.glob("v.docx*"))  # xoá tài liệu thì xoá cả bản xem trước


def test_docx_without_office_falls_back_to_text(db, word_version, client, users, monkeypatch, tmp_path):
    lecturer, url = Api(client, users["lecturer"]), f"/ingest/versions/{word_version.id}"
    run(db, word_version)
    page = lecturer("GET", f"{url}/pages/1").json()
    assert page["text"].startswith("Nội dung lấy từ tệp Word") and page["has_image"] is False
    assert lecturer("GET", f"{url}/pages/1/image").status_code == 404

    # Bản xem trước lệch số trang với văn bản (đang chờ xử lý lại) thì không hiện, tránh ảnh một đằng chữ một nẻo
    save_pdf(tmp_path / "v.docx.pdf", lambda d: [pdf_page(d, "a"), pdf_page(d, "b")])
    assert lecturer("GET", f"{url}/pages/1").json()["has_image"] is False


def test_failed_conversion_keeps_the_document_readable(db, word_version, monkeypatch):
    fake_word(monkeypatch, None)

    def broken(*_):
        raise OSError("không chạy được PowerShell")

    monkeypatch.setattr(office, "_run_office", broken)
    run(db, word_version)
    assert word_version.status == "ready" and page_count(db) == 1


def test_stopping_during_conversion_resumes_later(db, word_version, monkeypatch):
    fake_word(monkeypatch, None)
    stopping = []
    monkeypatch.setattr(office, "_run_office", lambda *_: stopping.append(1) or False)
    run(db, word_version, should_stop=lambda: bool(stopping))
    assert word_version.status == "processing" and page_count(db) == 0


def test_reading_pages_while_another_file_is_processed(tmp_path):
    """PyMuPDF dùng từ nhiều luồng cùng lúc sẽ sập nếu thiếu khoá."""
    path = save_pdf(tmp_path / "a.pdf", lambda d: [pdf_page(d, f"{n} {SENTENCE}") for n in range(12)])
    with ThreadPoolExecutor(4) as pool:
        images = [pool.submit(preview.render_page, path, n % 12 + 1, False) for n in range(24)]
        texts = [pool.submit(extract, path, 1) for _ in range(6)]
        assert all(image.result()[0].startswith(b"\x89PNG") for image in images)
        assert all(len(text.result()) == 12 for text in texts)
