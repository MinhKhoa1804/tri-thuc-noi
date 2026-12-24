"""Test chỉ mục ngược, BM25, đoạn trích, đồng bộ với CSDL và API tìm kiếm.

test_bm25.py là test đặc tả ngắn có từ đầu; tệp này kiểm tra kỹ hơn.
"""

import math
import random
import re
import threading

import pytest
from sqlalchemy.orm import sessionmaker

from app.contracts import Page
from app.modules.analytics.models import AccessLog
from app.modules.library.models import Course, Document, DocumentAccess, DocumentVersion, PageText
from app.modules.search import bm25, service
from app.modules.search.bm25 import BM25Index, make_snippet, query_terms, split_syllables
from tests.test_library import Api


def build(*texts, version_id=1):
    index = BM25Index()
    index.add_pages([Page(version_id, no, text) for no, text in enumerate(texts, 1)], "T")
    return index


def found(index, query, **kwargs):
    return [hit.page_no for hit in index.search(query, **kwargs)]


# ---------- Mục từ ----------


def test_split_syllables():
    assert split_syllables("Sắp   xếp, C++ và c#; my_func(1NF)!") == [
        "sắp", "xếp", "c++", "và", "c#", "my", "func", "1nf",
    ]


def test_query_terms_weights():
    assert query_terms("sap xep") == {"~sap": 1.0, "~xep": 1.0, "~sap_xep": 1.0}
    terms = query_terms("sắp xếp")
    assert terms["sắp_xếp"] == terms["sắp"] == 1.0
    assert terms["~sap_xep"] == terms["~sap"] == bm25.PLAIN_WEIGHT


# ---------- Xếp hạng ----------


def test_score_matches_formula_computed_by_hand():
    """So với công thức viết lại độc lập, trên truy vấn không dấu một âm tiết."""
    texts = ["stack stack queue", "stack heap heap heap tree", "queue tree"]
    index = build(*texts)
    lengths = [len(t.split()) for t in texts]
    average = sum(lengths) / 3
    idf = math.log((3 - 2 + 0.5) / (2 + 0.5) + 1)
    expected = {
        no: idf * tf * 2.5 / (tf + 1.5 * (0.25 + 0.75 * lengths[no - 1] / average))
        for no, tf in ((1, 2), (2, 1))
    }
    assert {h.page_no: h.score for h in index.search("stack")} == pytest.approx(expected, abs=1e-4)


def test_exact_accents_rank_first():
    index = build("Cách bán hàng, bán hàng, bán hàng.", "Kê cái bàn học vào góc.", "Ban nhạc tập luyện.")
    assert found(index, "bàn")[0] == 2
    assert sorted(found(index, "ban")) == [1, 2, 3]


def test_ocr_page_with_wrong_accents_is_still_found():
    index = build("Mắng một chiều lưu các phân tứ cùng kiểu.", "Cây có gốc và lá.")
    assert found(index, "mảng một chiều") == [1]


def test_word_beats_scattered_syllables():
    index = build(
        "Dữ của ai. Liệu hồn. Cấu xé nhau. Trúc xanh ngoài vườn nhà.",
        "Cấu trúc dữ liệu là cách tổ chức dữ liệu trong bộ nhớ.",
    )
    assert found(index, "cấu trúc dữ liệu")[0] == 2
    assert found(index, "cau truc du lieu")[0] == 2


def test_unicode_forms_and_tone_styles_are_equal():
    index = build("Tối ưu hóa truy vấn", "Trang khác")
    assert found(index, "tối ưu hoá") == [1]
    assert found(index, "to\u0302\u0301i u\u031bu ho\u0301a") == [1]


def test_empty_cases():
    assert BM25Index().search("a") == []
    index = build("Nội dung", "   ")
    assert len(index) == 1  # trang trắng không vào chỉ mục
    assert index.search("") == index.search("?!") == index.search("zzz") == []
    assert index.search("nội dung", allowed_versions=set()) == []


def test_filter_is_applied_before_taking_top_k():
    index = build(*["quicksort quicksort"] * 20, version_id=1)
    index.add_pages([Page(2, 1, "quicksort trong một trang dài hơn hẳn các trang khác")], "")
    hits = index.search("quicksort", k=3, allowed_versions={2})
    assert [h.version_id for h in hits] == [2]
    assert found(index, "quicksort", k=3) == [1, 2, 3]  # bằng điểm thì theo thứ tự trang


# ---------- Cập nhật, lưu đĩa, đa luồng ----------

WORDS = "thuật toán sắp xếp danh sách liên kết cây nhị phân đồ thị stack queue bàn bán".split()


def random_page(rng, version_id, page_no):
    return Page(version_id, page_no, " ".join(rng.choices(WORDS, k=rng.randint(1, 25))))


def state(index):
    return index._postings, index._total_length, {v: sorted(p) for v, p in index._versions.items()}


def test_incremental_updates_equal_fresh_build():
    rng = random.Random(7)
    index, current = BM25Index(), {}
    for _ in range(60):
        version_id = rng.randint(1, 6)
        if rng.random() < 0.4:
            index.remove_version(version_id)
            current.pop(version_id, None)
        else:
            current[version_id] = [random_page(rng, version_id, n) for n in range(1, rng.randint(2, 5))]
            index.add_pages(current[version_id], "")
    fresh = BM25Index()
    for pages in current.values():
        fresh.add_pages(pages, "")
    assert state(index) == state(fresh)
    for version_id in list(current):
        index.remove_version(version_id)
    assert state(index) == ({}, 0, {})


def test_save_and_load(tmp_path):
    index = build("Sắp xếp nhanh", 'Ký tự "lạ" \\ \n <b>')
    index.save(tmp_path)
    loaded = BM25Index.load(tmp_path)
    assert state(loaded) == state(index)
    assert loaded.search("sap xep") == index.search("sap xep")
    assert [p.name for p in tmp_path.iterdir()] == ["bm25.json"]
    assert len(BM25Index.load(tmp_path / "chua-co")) == 0


@pytest.mark.parametrize("content", ["{", "[]", '{"format": 99, "pages": []}', '{"format": 1}'])
def test_broken_index_file(tmp_path, content):
    (tmp_path / "bm25.json").write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        BM25Index.load(tmp_path)


def test_search_while_index_changes():
    rng = random.Random(1)
    batches = [[random_page(rng, v, n) for n in range(1, 6)] for v in range(1, 5)]
    index, errors, done = BM25Index(), [], threading.Event()

    def reader():
        while not done.is_set():
            try:
                index.search("sắp xếp cây nhị phân")
            except Exception as exc:
                errors.append(exc)

    threads = [threading.Thread(target=reader) for _ in range(3)]
    for thread in threads:
        thread.start()
    for _ in range(5):
        for pages in batches:
            index.add_pages(pages, "")
        index.remove_version(2)
    done.set()
    for thread in threads:
        thread.join()
    assert errors == []


# ---------- Đoạn trích ----------


def test_snippet_picks_window_with_most_keywords():
    text = "Sắp tới giờ học. " + "x " * 200 + "Thuật toán sắp xếp nhanh rất hay. " + "y " * 200
    snippet = make_snippet(text, ["sắp", "xếp", "nhanh"])
    assert "<mark>sắp xếp nhanh</mark>" in snippet
    assert snippet.startswith("… ") and snippet.endswith(" …")
    assert len(re.sub("</?mark>", "", snippet)) <= 200 + 4


def test_snippet_keeps_original_text():
    assert make_snippet("Dùng #include <stdio.h>\ntrong C.", ["stdio"]) == (
        "Dùng #include <<mark>stdio</mark>.h> trong C."
    )
    assert make_snippet("Thẻ <mark>giả</mark> mạo", ["mạo"]) == "Thẻ giả <mark>mạo</mark>"


def test_snippet_accents():
    text = "Cái bàn và bán hàng"
    assert make_snippet(text, ["bàn"]) == "Cái <mark>bàn</mark> và bán hàng"
    assert make_snippet(text, ["ban"]) == "Cái <mark>bàn</mark> và <mark>bán</mark> hàng"
    assert make_snippet("Cái bán", ["bàn"]) == "Cái <mark>bán</mark>"


def test_snippet_random_texts_are_well_formed():
    rng = random.Random(3)
    for _ in range(300):
        text = " ".join(rng.choices(WORDS + ["a" * 150, "."], k=rng.randint(1, 120)))
        width = rng.choice([20, 80, 200])
        snippet = make_snippet(text, rng.sample(WORDS, 2), width)
        assert snippet.count("<mark>") == snippet.count("</mark>")
        plain = re.sub("</?mark>", "", snippet).removeprefix("… ").removesuffix(" …").strip()
        assert plain in text
        assert set(plain.split()) <= set(text.split())  # không cắt giữa chữ


# ---------- Đồng bộ với CSDL và API ----------


@pytest.fixture
def library(db, users):
    """Hai học phần, mỗi học phần một tài liệu một trang; học viên chỉ được xem tài liệu đầu."""
    made = []
    for code, text in (("KTLT", "Thuật toán sắp xếp nhanh"), ("CTDL", "Sắp xếp trộn")):
        course = Course(code=code, name=code)
        db.add(course)
        db.flush()
        document = Document(
            course_id=course.id, title=f"Tài liệu {code}", author="A", kind="slide",
            license_note="L", created_by=users["lecturer"].id,
        )
        db.add(document)
        db.flush()
        add_version(db, document, 1, text)
        made.append(document)
    db.add(DocumentAccess(document_id=made[0].id, role="student", can_view=True))
    db.commit()
    return made


def add_version(db, document, number, text, status="ready"):
    row = DocumentVersion(
        document_id=document.id, version_no=number, file_path="x", file_type="pdf", sha256=str(number),
        status=status, uploaded_by=document.created_by,
    )
    db.add(row)
    db.flush()
    document.current_version_id = row.id
    db.add(PageText(version_id=row.id, page_no=1, text=text))
    db.commit()
    return row


def refresh(db):
    service.refresh(sessionmaker(bind=db.get_bind()))


def titles(response):
    assert response.status_code == 200, response.text
    return [hit["document_title"] for hit in response.json()]


def test_api_respects_permissions_and_course(db, users, client, library):
    refresh(db)
    lecturer, student = Api(client, users["lecturer"]), Api(client, users["student"])
    assert set(titles(lecturer("GET", "/search?q=sap xep"))) == {"Tài liệu KTLT", "Tài liệu CTDL"}
    assert titles(student("GET", "/search?q=sap xep")) == ["Tài liệu KTLT"]
    other = library[1].course_id
    assert titles(lecturer("GET", f"/search?q=sap xep&course_id={other}")) == ["Tài liệu CTDL"]
    assert titles(student("GET", f"/search?q=sap xep&course_id={other}")) == []
    (hit,) = student("GET", "/search?q=sắp xếp").json()
    assert hit.keys() == {"version_id", "document_title", "page_no", "score", "snippet"}
    assert "<mark>sắp xếp</mark>" in hit["snippet"]


def test_api_input_and_log(db, users, client, library):
    student = Api(client, users["student"])
    assert student("GET", "/search?q=%20").json() == []
    assert student("GET", "/search?q=a&k=0").status_code == 422
    assert student("GET", "/search?q=" + "a" * 201).status_code == 422
    assert client.get("/api/search?q=a").status_code == 401
    student("GET", "/search?q=cây")
    assert [(r.action, r.query) for r in db.query(AccessLog)] == [("search", "cây")]


def test_renamed_document_shows_new_title(db, users, client, library):
    refresh(db)
    library[0].title = "Tên mới"
    db.commit()
    assert titles(Api(client, users["student"])("GET", "/search?q=nhanh")) == ["Tên mới"]


def test_refresh_follows_versions_and_deletion(db, library, search_index):
    refresh(db)
    first = library[0].current_version_id
    second = add_version(db, library[0], 2, "Bản hai", status="processing")
    refresh(db)
    assert first in search_index.version_ids()  # bản mới chưa xong thì giữ bản cũ
    second.status = "ready"
    db.commit()
    refresh(db)
    assert search_index.version_ids() == {second.id, library[1].current_version_id}
    second.status = "pending"  # xử lý lại: quay về bản cũ
    db.commit()
    refresh(db)
    assert first in search_index.version_ids() and second.id not in search_index.version_ids()


def test_index_survives_restart_and_rebuilds_when_broken(db, library, search_index):
    refresh(db)
    file = service.settings.index_dir / "bm25.json"
    service.load()
    assert state(service._index) == state(search_index)
    file.write_text("hỏng", encoding="utf-8")
    service.load()
    assert len(service._index) == 0
    refresh(db)
    assert state(service._index) == state(search_index)


def test_refresh_failure_does_not_raise(db, library, monkeypatch):
    monkeypatch.setattr(service, "searchable_version_ids", lambda _: 1 / 0)
    refresh(db)
