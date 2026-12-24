"""Test bộ ôn tập: nhận chương, chọn đoạn, kiểm tra thẻ, ghép câu trắc nghiệm, tóm tắt, API (LLM giả)."""

import time

import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import sessionmaker

from app.contracts import Chunk, Page
from app.modules.auth.models import User
from app.modules.library.models import Course, Document, DocumentAccess, DocumentVersion, PageText
from app.modules.rag import llm
from app.modules.study import cards as algorithm
from app.modules.study import jobs, service, summary
from app.modules.study.cards import (
    Card,
    Section,
    build_quiz,
    chunk_score,
    clean_card,
    find_chapters,
    is_repeated,
    reading_plan,
)
from app.modules.study.models import StudyCard, StudyPoint, StudySet
from app.modules.study.summary import MAX_PARTS, Part, Point, Sentence, ground, key_sentences, split_parts, text_rank
from tests.test_library import Api

FACTS = [
    ("Ngăn xếp", "cấu trúc dữ liệu lấy phần tử vào sau ra trước"),
    ("Hàng đợi", "danh sách phục vụ theo thứ tự ai đến sớm được xử lý sớm"),
    ("Đệ quy", "kỹ thuật cho một hàm tự gọi lại chính nó"),
    ("Con trỏ", "biến lưu địa chỉ của ô nhớ khác"),
    ("Biên dịch", "quá trình chuyển mã nguồn thành mã máy"),
    ("Đồ thị", "tập hợp các đỉnh nối với nhau bởi các cạnh"),
]
SUMMARY = {f"{term} là {description}" for term, description in FACTS}
PADDING = " Phần này được trình bày kỹ hơn trong giáo trình, học viên nên đọc lại trước khi làm bài thực hành." * 3


def page_text(term, description):
    return f"{term} là {description}.{PADDING}"


# ---------- Nhận chương ----------


def test_find_chapters_skips_contents_and_sentences():
    texts = [
        "MỤC LỤC\nChương 1. Mở đầu\nChương 2. Hàm\nChương 3. Mảng",
        "CHƯƠNG 1. MỞ ĐẦU\nChương 1 cung cấp kiến thức nền.",
        "Nội dung tiếp theo",
        "Chương II: Hàm\nchương trình: chạy từ hàm main",
        "Chương 1. Mở đầu ........ 2",
    ]
    pages = [Page(1, n, text) for n, text in enumerate(texts, 1)]
    assert find_chapters(pages) == [Section("CHƯƠNG 1. MỞ ĐẦU", 2, 3), Section("Chương II: Hàm", 4, 5)]
    assert find_chapters([Page(1, 1, "Không có chương")]) == [] == find_chapters([])


# ---------- Chọn đoạn ----------


def test_chunk_score_skips_exercises_contents_and_code():
    prose = page_text(*FACTS[0])
    assert chunk_score(prose) > chunk_score(PADDING) > 0
    assert chunk_score("Ngắn quá") == 0
    assert chunk_score(prose + "\nA. Một\nB. Hai\nC. Ba\nD. Bốn") == 0
    assert chunk_score(prose + "\nBài 1. ..... 5\nMục 2 ...... 6\nMục 3 ...... 7") == 0
    assert chunk_score("def tong(a, b):\n    return a + b\nprint(tong(1, 2))\n" * 6) == 0


def test_reading_plan_spreads_over_the_whole_range():
    chunks = [Chunk(i, 1, i, page_text(*FACTS[0])) for i in range(1, 41)]
    pages = [chunk.page_no for chunk in reading_plan(chunks, 8)]
    assert len(pages) == len(set(pages)) == 12
    assert pages[:4] == [1, 11, 21, 31]  # vòng đầu: mỗi phần tư một đoạn
    assert reading_plan([], 8) == []


# ---------- Kiểm tra thẻ ----------


def test_clean_card_keeps_grounded_cards():
    chunk = Chunk(0, 1, 7, "RAM (bộ nhớ truy cập ngẫu nhiên) là bộ nhớ tạm thời chứa chương trình đang dùng.")
    card = clean_card("RAM (bộ nhớ truy cập ngẫu nhiên)", "là bộ nhớ tạm thời chứa chương trình đang dùng.", chunk)
    assert card == Card(7, "RAM (bộ nhớ truy cập ngẫu nhiên)", "Bộ nhớ tạm thời chứa chương trình đang dùng")


def test_clean_card_drops_the_word_concept():
    chunk = Chunk(0, 1, 1, "Khái niệm lớp là một cấu trúc dùng để mô tả một kiểu đối tượng.")
    card = clean_card("Khái niệm lớp", "Khái niệm lớp là một cấu trúc dùng để mô tả một kiểu đối tượng", chunk)
    assert card == Card(1, "Lớp", "Một cấu trúc dùng để mô tả một kiểu đối tượng")


@pytest.mark.parametrize(
    ("term", "description"),
    [
        ("ROM", "Bộ nhớ tạm thời chứa chương trình đang dùng"),  # khái niệm không có trong đoạn
        ("RAM", "Thiết bị kết nối mạng không dây tốc độ cao"),  # mô tả không có trong đoạn
        ("RAM", "Nơi mà RAM tạm thời chứa chương trình đang dùng"),  # lộ đáp án
        ("RAM (bộ nhớ truy cập ngẫu nhiên)", "Bộ nhớ truy cập ngẫu nhiên"),  # chỉ diễn lại cái tên
        ("Ổ cứng", "Bộ nhớ tạm thời chứa chương trình đang dùng"),  # mô tả của khái niệm khác ở xa
        ("", ""),
    ],
)
def test_clean_card_rejects_unusable_cards(term, description):
    text = "RAM (bộ nhớ truy cập ngẫu nhiên) là bộ nhớ tạm thời chứa chương trình đang dùng." + PADDING * 2
    assert clean_card(term, description, Chunk(0, 1, 1, text + " Ổ cứng lưu trữ lâu dài.")) is None


def test_repeated_cards():
    cards = [Card(1, "Ngăn xếp", FACTS[0][1])]
    assert is_repeated(Card(2, "ngan xep", "một mô tả hoàn toàn khác hẳn"), cards)
    assert is_repeated(Card(2, "Stack", FACTS[0][1] + " nhé"), cards)
    assert not is_repeated(Card(2, *FACTS[1]), cards)


# ---------- Trắc nghiệm ----------


def test_quiz_has_one_right_answer_and_stable_order():
    cards = [Card(n, *fact) for n, fact in enumerate(FACTS, 1)]
    quiz = build_quiz(cards, seed=3)
    assert len(quiz) == len(cards) and quiz == build_quiz(cards, seed=3)
    for question in quiz:
        card = cards[question.card]
        assert len(set(question.options)) == 4
        assert question.options[question.correct] == (card.description if question.card % 2 == 0 else card.term)
    assert len({question.correct for question in quiz}) > 1  # đáp án đúng không luôn ở một chỗ


def test_quiz_avoids_answers_that_could_also_be_right():
    cards = [Card(n, *fact) for n, fact in enumerate(FACTS, 1)]
    cards.insert(1, Card(1, "Ngăn xếp liên kết", "ngăn xếp cài đặt bằng danh sách móc nối"))
    first = build_quiz(cards, seed=1)[0]
    assert "ngăn xếp cài đặt bằng danh sách móc nối" not in first.options
    assert build_quiz(cards[:3], seed=1) == []  # không đủ ba đáp án sai


# ---------- Tóm tắt ----------

LINES = [
    "Mạng máy tính gồm nhiều thiết bị nối với nhau để trao đổi dữ liệu.",
    "Thiết bị trong mạng máy tính trao đổi dữ liệu qua dây hoặc sóng vô tuyến.",
    "Hôm nay trời đẹp nên cả lớp rủ nhau đi đá bóng ngoài sân.",
    "Bộ định tuyến là thiết bị nối các mạng và chuyển dữ liệu giữa chúng.",
]


def sentences(*texts):
    return [Sentence(n, text) for n, text in enumerate(texts, 1)]


def test_split_parts_follows_numbered_headings():
    body = "\n".join(LINES * 2)
    pages = [
        Page(1, 1, f"CHƯƠNG 6. MẠNG VÀ INTERNET\n1. Khái niệm mạng\na. Mở đầu\n{body}\n2. Mục ngắn\n{LINES[0]}"),
        Page(1, 2, f"3. Thiết bị\nSwitch\nTăng số cổng mạng có dây để nối thêm\nmáy tính, tivi, camera\n{body}"),
        Page(1, 3, f"Hình 1. Sơ đồ mạng của gia đình\nx = tinh(1) # mã nguồn không tóm tắt được\n{LINES[0]}"),
        Page(1, 4, f"Câu hỏi ôn tập chương 6\n{body}"),
    ]
    parts = split_parts(pages)
    assert [part.title for part in parts] == ["Khái niệm mạng", "Thiết bị"]  # mục ngắn gộp vào mục trước
    assert len(parts[0].sentences) == 9
    assert parts[1].sentences[0] == Sentence(2, "Switch: Tăng số cổng mạng có dây để nối thêm máy tính, tivi, camera")
    assert parts[1].sentences[-1] == Sentence(3, LINES[0]) and len(parts[1].sentences) == 10
    assert split_parts([]) == []


def test_split_parts_limits_the_number_of_calls():
    body = "\n".join(LINES * 2)
    many = split_parts([Page(1, n, f"{n}. Mục số {n}\n{body}") for n in range(1, 41)])
    assert len(many) == MAX_PARTS and sum(len(part.sentences) for part in many) == 40 * 8
    plain = split_parts([Page(1, n, body) for n in range(1, 31)])  # không có mục con: chia đều theo độ dài
    assert 2 <= len(plain) <= MAX_PARTS and sum(len(part.sentences) for part in plain) == 30 * 8


def test_text_rank_prefers_sentences_that_share_the_topic():
    scores = text_rank(sentences(*LINES))
    assert min(scores) == scores[2]
    assert text_rank([]) == [] and len(text_rank(sentences("Một câu duy nhất"))) == 1


def test_key_sentences_keep_order_without_repeats(monkeypatch):
    monkeypatch.setattr(summary, "SOURCE_SIZE", 220)
    chosen = key_sentences(Part("", sentences(*LINES, LINES[0])))
    assert len({s.text for s in chosen}) == len(chosen) and LINES[2] not in {s.text for s in chosen}
    assert [s.page_no for s in chosen] == sorted(s.page_no for s in chosen)


def test_ground_requires_words_numbers_and_negation_from_the_source():
    source = sentences("Băng tần 2,4 GHz phủ xa hơn nhưng chậm hơn.", "Băng tần 5 GHz nhanh hơn nhưng phủ gần hơn.")
    assert ground("băng tần 5 GHz nhanh hơn nhưng phủ gần", source) == Point(2, "Băng tần 5 GHz nhanh hơn nhưng phủ gần")
    assert ground("Băng tần 6 GHz nhanh hơn nhưng phủ gần", source) is None
    assert ground("Băng tần 5 GHz không nhanh hơn nhưng phủ gần", source) is None
    assert ground("Bộ định tuyến chuyển dữ liệu giữa các mạng", source) is None


def test_summarize_falls_back_to_the_original_sentences(monkeypatch):
    monkeypatch.setattr(llm, "generate", lambda *args, **kwargs: {"y_chinh": ["Một điều hoàn toàn bịa đặt ra"]})
    points = summary.summarize(Part("Mạng", sentences(*LINES)))
    assert len(points) == 2 and all(point.text in LINES for point in points)
    assert summary.summarize(Part("Trống")) == []


# ---------- Sinh và API ----------


@pytest.fixture
def document(db, users):
    """Tài liệu 6 trang, mỗi trang một khái niệm; học viên được xem."""
    course = Course(code="KTLT", name="Kỹ thuật lập trình")
    db.add(course)
    db.flush()
    row = Document(
        course_id=course.id, title="Giáo trình", author="A", kind="slide", license_note="L",
        created_by=users["lecturer"].id,
    )
    db.add(row)
    db.flush()
    version = DocumentVersion(
        document_id=row.id, version_no=1, file_path="v.pdf", file_type="pdf", sha256="x", status="ready",
        uploaded_by=users["lecturer"].id,
    )
    db.add_all([version, DocumentAccess(document_id=row.id, role="student", can_view=True)])
    db.flush()
    db.add_all(PageText(version_id=version.id, page_no=n, text=page_text(*f)) for n, f in enumerate(FACTS, 1))
    db.commit()
    return row


@pytest.fixture
def api(client, users, monkeypatch):
    monkeypatch.setattr(jobs, "enqueue", lambda set_id: None)
    return {role: Api(client, user) for role, user in users.items()}


@pytest.fixture
def fake_llm(monkeypatch):
    """LLM giả: trả đúng nội dung có trong đoạn, kèm một thẻ và một ý bịa để thử phần kiểm tra.

    `calls` chỉ đếm các lần rút thẻ, không đếm các lần viết tóm tắt.
    """
    calls = []

    def generate(_, user, fields, max_tokens):
        if "y_chinh" in fields:
            return {"y_chinh": [*(f"{t} là {d}" for t, d in FACTS if f"{t} là" in user), "Điều không hề có ở đây"]}
        calls.append(user)
        found = [{"khai_niem": t, "mo_ta": d} for t, d in FACTS if f"{t} là" in user]
        return {"the": [*found, {"khai_niem": "Bịa", "mo_ta": "điều không hề có trong học liệu"}]}

    monkeypatch.setattr(llm, "generate", generate)
    return calls


def run(db, set_id, **kwargs):
    service.generate(set_id, sessionmaker(bind=db.get_bind()), **kwargs)
    db.expire_all()


def new_set(api, document, **changes):
    body = {"document_id": document.id, "title": "Ôn chương 1", "page_from": 1, "page_to": 6, "target": 6}
    return api("POST", "/study/sets", json=body | changes)


def test_from_generation_to_publishing(db, api, document, fake_llm):
    lecturer, student = api["lecturer"], api["student"]
    created = new_set(lecturer, document)
    assert created.status_code == 202 and created.json()["status"] == "pending"
    url = f"/study/sets/{created.json()['id']}"
    assert lecturer("PATCH", url, json={"published": True}).status_code == 409  # chưa sinh xong

    run(db, created.json()["id"])
    body = lecturer("GET", url).json()
    assert (body["status"], body["card_count"], len(body["quiz"])) == ("ready", 6, 6)
    assert [card["page_no"] for card in body["cards"]] == [1, 2, 3, 4, 5, 6]
    assert "Bịa" not in {card["term"] for card in body["cards"]}
    assert body["summary"] and all(point["text"] in SUMMARY for point in body["summary"])

    # Học viên chỉ thấy sau khi giảng viên công bố
    assert student("GET", url).status_code == 404 and student("GET", "/study/sets").json() == []
    assert lecturer("PATCH", url, json={"published": True}).json()["published"] is True
    seen = student("GET", url).json()
    assert len(seen["cards"]) == 6 and seen["can_manage"] is False and seen["summary"] == body["summary"]
    assert student("PATCH", url, json={"published": False}).status_code == 403

    # Xoá một thẻ sai thì thẻ đó biến khỏi mọi câu trắc nghiệm
    card = body["cards"][0]
    assert lecturer("DELETE", f"{url}/cards/{card['id']}").status_code == 204
    assert lecturer("DELETE", f"{url}/cards/{card['id']}").status_code == 404
    quiz = student("GET", url).json()["quiz"]
    assert len(quiz) == 5
    assert not {card["term"], card["description"]} & {option for q in quiz for option in q["options"]}

    # Xoá một ý sai khỏi bản tóm tắt
    point = f"{url}/points/{body['summary'][0]['id']}"
    assert student("DELETE", point).status_code == 403
    assert [lecturer("DELETE", point).status_code for _ in range(2)] == [204, 404]
    assert student("GET", url).json()["summary"] == body["summary"][1:]

    # Mất quyền xem tài liệu thì mất luôn bộ ôn tập
    for rule in db.scalars(select(DocumentAccess)):
        db.delete(rule)
    db.commit()
    assert student("GET", url).status_code == 404

    assert lecturer("DELETE", url).status_code == 204
    assert db.scalars(select(StudyCard)).all() == [] == db.scalars(select(StudyPoint)).all()


def test_only_the_creator_or_admin_manages(db, api, client, document, fake_llm, users):
    other = User(username="gv02", password_hash="x", full_name="GV 2", role="lecturer")
    db.add_all([other, DocumentAccess(document_id=document.id, role="lecturer", can_view=True)])
    db.commit()
    set_id = new_set(api["lecturer"], document).json()["id"]
    run(db, set_id)
    url, second = f"/study/sets/{set_id}", Api(client, other)
    assert second("GET", url).status_code == 404
    api["admin"]("PATCH", url, json={"published": True})
    assert second("GET", url).status_code == 200 and second("DELETE", url).status_code == 403


def test_create_is_validated(db, api, document):
    lecturer = api["lecturer"]
    assert new_set(api["student"], document).status_code == 403
    assert new_set(lecturer, document, document_id=99).status_code == 404
    for bad in ({"page_to": 7}, {"page_from": 0}, {"page_from": 5, "page_to": 2}, {"target": 500}, {"title": " "}):
        assert new_set(lecturer, document, **bad).status_code == 422, bad
    assert [new_set(lecturer, document).status_code for _ in range(4)] == [202, 202, 202, 409]
    outline = lecturer("GET", f"/study/documents/{document.id}/outline").json()
    assert outline == {"total_pages": 6, "chapters": []}


def test_page_range_and_target_are_respected(db, api, document, fake_llm):
    set_id = new_set(api["lecturer"], document, page_from=2, page_to=6, target=4).json()["id"]
    run(db, set_id)
    pages = [card.page_no for card in db.scalars(select(StudyCard))]
    assert len(pages) == 4 and min(pages) >= 2


def test_llm_failure_keeps_what_was_generated(db, api, document, fake_llm, monkeypatch):
    working = llm.generate

    def fails_later(*args, **kwargs):
        if len(fake_llm) >= 2:
            raise llm.LlmUnavailable("Trợ lý tạm thời không hoạt động")
        return working(*args, **kwargs)

    monkeypatch.setattr(llm, "generate", fails_later)
    lecturer = api["lecturer"]
    partial, empty = new_set(lecturer, document).json()["id"], new_set(lecturer, document).json()["id"]
    run(db, partial)
    run(db, empty)
    body = lecturer("GET", f"/study/sets/{partial}").json()
    assert (body["status"], body["card_count"]) == ("ready", 2) and "tạm thời" in body["error"]
    assert lecturer("GET", f"/study/sets/{empty}").json()["status"] == "failed"


def test_range_without_concepts_is_explained(db, api, document, monkeypatch):
    monkeypatch.setattr(algorithm, "read_cards", lambda chunk: [])
    monkeypatch.setattr(summary, "summarize", lambda part: [])
    set_id = new_set(api["lecturer"], document).json()["id"]
    run(db, set_id)
    body = api["lecturer"]("GET", f"/study/sets/{set_id}").json()
    assert body["status"] == "failed" and "khoảng trang khác" in body["error"]


def test_interrupted_set_starts_over_without_duplicates(db, api, document, fake_llm):
    set_id = new_set(api["lecturer"], document).json()["id"]
    run(db, set_id, should_stop=lambda: len(fake_llm) >= 2)
    assert db.get(StudySet, set_id).status == "pending" and service.unfinished_sets(db) == [set_id]
    run(db, set_id)
    assert db.get(StudySet, set_id).status == "ready"
    assert len(db.scalars(select(StudyCard)).all()) == 6
    texts = [point.text for point in db.scalars(select(StudyPoint))]
    assert texts and len(texts) == len(set(texts))


def test_set_deleted_while_generating(db, api, document, fake_llm, monkeypatch):
    lecturer = api["lecturer"]
    set_id = new_set(lecturer, document).json()["id"]
    working = llm.generate

    def delete_first(*args, **kwargs):
        lecturer("DELETE", f"/study/sets/{set_id}")
        return working(*args, **kwargs)

    monkeypatch.setattr(llm, "generate", delete_first)
    run(db, set_id)
    # Dừng ngay sau lần gọi đầu, không viết tiếp cho một bộ đã xoá
    assert fake_llm == [] and db.scalars(select(StudyPoint)).all() == []


@pytest.mark.parametrize("replaced_at", [1, 3])  # khi đang viết tóm tắt; khi đang rút thẻ
def test_new_set_reusing_the_id_gets_nothing_from_the_deleted_one(
    db, api, document, fake_llm, monkeypatch, replaced_at
):
    """SQLite cấp lại số của bộ vừa xoá cho bộ tạo sau, nên chỉ hỏi "còn bộ số này không" là chưa đủ."""
    lecturer = api["lecturer"]
    set_id = new_set(lecturer, document, page_from=1, page_to=3).json()["id"]
    working, calls = llm.generate, []

    def replace_midway(*args, **kwargs):
        calls.append(args)
        if len(calls) == replaced_at:
            time.sleep(0.05)
            lecturer("DELETE", f"/study/sets/{set_id}")
            assert new_set(lecturer, document, page_from=5, page_to=6).json()["id"] == set_id
        return working(*args, **kwargs)

    monkeypatch.setattr(llm, "generate", replace_midway)
    run(db, set_id)
    assert len(calls) == replaced_at  # dừng ngay, không viết tiếp cho bộ đã xoá
    assert db.get(StudySet, set_id).status == "pending"
    assert db.scalars(select(StudyPoint)).all() == [] == db.scalars(select(StudyCard)).all()

    run(db, set_id)  # đến lượt bộ mới
    assert db.get(StudySet, set_id).status == "ready"
    assert {card.page_no for card in db.scalars(select(StudyCard))} == {5, 6}
    assert {point.page_no for point in db.scalars(select(StudyPoint))} <= {5, 6}


def test_waiting_set_from_the_previous_release_is_still_generated(db, api, document, fake_llm):
    """Bộ tạo trước khi nâng cấp có giờ tạo do SQLite điền, không có phần lẻ của giây."""
    set_id = new_set(api["lecturer"], document).json()["id"]
    db.execute(text("UPDATE study_sets SET created_at = '2026-12-20 02:00:00'"))
    db.commit()
    run(db, set_id)
    assert db.get(StudySet, set_id).status == "ready"
