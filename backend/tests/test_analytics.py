"""Test thống kê: gom chủ đề, số liệu theo ngày, quyền xem."""

from datetime import datetime

import pytest

from app.modules.analytics import service
from app.modules.analytics.models import AccessLog
from app.modules.analytics.topics import group_questions
from app.modules.library.models import DocumentAccess
from app.modules.rag.models import QaLog
from tests.test_library import Api
from tests.test_search import library  # noqa: F401 (fixture)

NOW = datetime(2026, 12, 24, 5, 0)  # 12 giờ trưa ngày 24/12 ở Việt Nam


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    monkeypatch.setattr(service, "_utc_now", lambda: NOW)


@pytest.fixture
def staff(client, users):
    return Api(client, users["lecturer"])


def topics(questions, limit=10):
    return [(t.topic, t.count) for t in group_questions(questions, limit)]


def visit(db, user, when, action="view", document=None):
    db.add(AccessLog(user_id=user.id, action=action, document_id=document and document.id, created_at=when))
    db.commit()


def asked(db, user, question, found=True, versions=(), course_id=None, when=NOW):
    citations = [{"version_id": v, "document_title": "T", "page_no": 1, "quote": "q"} for v in versions]
    db.add(
        QaLog(
            user_id=user.id, course_id=course_id, question=question, answer="A", found=found,
            citations=citations, latency_ms=1, created_at=when,
        )
    )
    db.commit()


# ---------- Gom chủ đề ----------


def test_topics_share_a_phrase_with_or_without_accents():
    questions = ["Ngăn xếp là gì?", "ngan xep dung de lam gi", "Cách cài đặt ngăn xếp?", "Hôm nay trời mưa không?"]
    assert topics(questions) == [("Ngăn xếp", 3)]


def test_accentless_questions_only_join_known_topics():
    """Bỏ dấu thì "đệ" giống "để", "con" giống "còn": vẫn phải nhận ra chủ đề, không tạo chủ đề rác."""
    assert topics(["Đệ quy là gì?", "de quy la gi"]) == [("Đệ quy", 2)]
    assert topics(["con tro dung de lam gi", "Con trỏ là gì?"]) == [("Con trỏ", 2)]
    assert topics(["mang dung de lam gi", "ham dung de lam gi"]) == []


def test_similar_words_stay_apart():
    questions = [
        "Ngăn xếp là gì?", "Ngăn xếp dùng khi nào?", "Sắp xếp là gì?", "Sắp xếp nổi bọt ra sao?",
        "Cây nhị phân là gì?", "Duyệt cây nhị phân thế nào?",
        "Tìm kiếm nhị phân là gì?", "Khi nào dùng tìm kiếm nhị phân?",
    ]
    assert {t for t, _ in topics(questions)} == {"Ngăn xếp", "Sắp xếp", "Cây nhị phân", "Tìm kiếm nhị phân"}


def test_question_words_are_not_topics():
    assert topics(["Khoá chính dùng để làm gì?", "Vòng lặp dùng để làm gì?"]) == []


def test_topic_keeps_common_capitalisation():
    assert topics(["Dùng SQL thế nào?", "sql la gi", "Học SQL ra sao?"]) == [("SQL", 3)]


def test_samples_are_distinct_but_all_questions_count():
    [topic] = group_questions(["Đệ quy là gì?", "đệ quy  là gì?", "Khi nào dùng đệ quy?"], 10)
    assert (topic.count, len(topic.sample_questions)) == (3, 2)


def test_repeated_question_does_not_make_its_own_topic():
    questions = [*["Viết hàm đệ quy tính giai thừa"] * 5, "Đệ quy là gì?", "Đệ quy là gì"]
    assert topics(questions) == [("Đệ quy", 7)]
    repeated = "Làm sao đăng ký tín chỉ?"
    assert topics([repeated, repeated, "Đồ thị là gì?"]) == [(repeated, 2)]


def test_topics_sorted_and_limited():
    questions = ["Con trỏ là gì?", "Con trỏ dùng khi nào?", *["Đồ thị là gì?"] * 2, "Vẽ đồ thị thế nào?"]
    assert topics(questions) == [("Đồ thị", 3), ("Con trỏ", 2)]
    assert topics(questions, limit=1) == [("Đồ thị", 3)]
    assert topics([]) == topics(["", "???"]) == []


# ---------- Tổng quan ----------


def test_overview_counts_by_vietnam_day(db, users, staff, library):
    visit(db, users["student"], datetime(2026, 12, 23, 16, 59))  # 23 giờ 59 ngày 23 ở Việt Nam
    visit(db, users["student"], datetime(2026, 12, 23, 17, 0), "search")  # 0 giờ ngày 24
    visit(db, users["student"], NOW, "ask")
    visit(db, users["student"], datetime(2026, 12, 21, 16, 59))  # ngày 21: ngoài khoảng 3 ngày
    asked(db, users["student"], "Câu 1")
    asked(db, users["student"], "Câu 2", found=False)
    asked(db, users["student"], "Câu cũ", found=False, when=datetime(2026, 12, 1))

    assert staff("GET", "/stats/overview?days=3").json() == {
        "visits_by_day": [
            {"date": "2026-12-22", "count": 0},
            {"date": "2026-12-23", "count": 1},
            {"date": "2026-12-24", "count": 2},
        ],
        "documents": 2,
        "questions": 2,
        "unanswered_rate": 0.5,
    }


def test_overview_of_empty_library(staff):
    body = staff("GET", "/stats/overview").json()
    assert (len(body["visits_by_day"]), body["documents"], body["questions"]) == (30, 0, 0)
    assert body["unanswered_rate"] is None


# ---------- Tài liệu dùng nhiều ----------


def test_top_documents(db, users, staff, library):
    first, second = library
    for action, document in (("view", first), ("view", second), ("download", second), ("search", None)):
        visit(db, users["student"], NOW, action, document)
    visit(db, users["student"], datetime(2026, 1, 1), "view", first)  # quá cũ

    expected = [
        {"document_id": second.id, "title": "Tài liệu CTDL", "views": 1, "downloads": 1},
        {"document_id": first.id, "title": "Tài liệu KTLT", "views": 1, "downloads": 0},
    ]
    assert staff("GET", "/stats/top-documents").json() == expected
    assert staff("GET", "/stats/top-documents?limit=1").json() == expected[:1]


# ---------- Quyền ----------


def test_lecturer_sees_only_permitted_content(db, users, staff, client, library):
    """Tài liệu 2 thuộc người khác: giảng viên không thấy tên tài liệu và câu hỏi dẫn nguồn từ đó."""
    first, second = library
    second.created_by = users["admin"].id
    for document in library:
        visit(db, users["student"], NOW, "view", document)
    for question in ("Đồ thị là gì?", "Đồ thị dùng khi nào?"):
        asked(db, users["student"], question, versions=[second.current_version_id])
    for question in ("Con trỏ là gì?", "Con trỏ dùng khi nào?"):
        asked(db, users["student"], question, versions=[first.current_version_id])

    def seen(api):
        documents = [row["document_id"] for row in api("GET", "/stats/top-documents").json()]
        return documents, {row["topic"] for row in api("GET", "/stats/top-topics").json()}

    assert seen(staff) == ([first.id], {"Con trỏ"})
    assert seen(Api(client, users["admin"])) == ([first.id, second.id], {"Con trỏ", "Đồ thị"})

    db.add(DocumentAccess(document_id=second.id, role="lecturer", can_view=True))
    db.commit()
    assert seen(staff) == ([first.id, second.id], {"Con trỏ", "Đồ thị"})


def test_top_topics_filters(db, users, staff, library):
    course_id = library[0].course_id
    for question in ("Con trỏ là gì?", "Con trỏ dùng khi nào?"):
        asked(db, users["student"], question, course_id=course_id)
    for question in ("Đồ thị là gì?", "Đồ thị dùng khi nào?"):
        asked(db, users["student"], question, when=datetime(2026, 1, 1))

    assert staff("GET", f"/stats/top-topics?course_id={course_id}").json() == [
        {"topic": "Con trỏ", "count": 2, "sample_questions": ["Con trỏ dùng khi nào?", "Con trỏ là gì?"]}
    ]
    assert staff("GET", "/stats/top-topics?course_id=999").json() == []
    assert len(staff("GET", "/stats/top-topics?days=365").json()) == 2


@pytest.mark.parametrize("path", ["overview", "top-documents", "top-topics"])
def test_students_blocked_and_limits_checked(client, users, staff, path):
    assert Api(client, users["student"])("GET", f"/stats/{path}").status_code == 403
    assert client.get(f"/api/stats/{path}").status_code == 401
    assert staff("GET", f"/stats/{path}?days=0").status_code == 422
    assert staff("GET", f"/stats/{path}?days=366").status_code == 422
