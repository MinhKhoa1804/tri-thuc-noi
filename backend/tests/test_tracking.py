"""Test theo dõi học tập: lưu kết quả trắc nghiệm, ai đã làm, ai đã giao việc gì."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.core.security import LOCKED
from app.modules.auth.models import ClassGroup, User
from app.modules.library.models import Course, Document, DocumentAccess, DocumentVersion
from app.modules.library.permissions import can_view_clause, students_who_can_view
from app.modules.study.models import StudyAttempt, StudyCard, StudySet
from tests.test_library import Api
from tests.test_study import FACTS


@pytest.fixture
def people(db, users):
    """Lớp KTLT-01: lecturer, student, hv2. Lớp CTDL-01: outsider. Ngoài lớp: gv2, co, locked."""
    everyone = dict(users)
    group = users["student"].classes[0]
    users["lecturer"].classes.append(group)
    password_hash = users["admin"].password_hash
    for name, role, password in (
        ("hv2", "student", password_hash),
        ("outsider", "student", password_hash),
        ("locked", "student", LOCKED),
        ("gv2", "lecturer", password_hash),
        ("co", "co_admin", password_hash),
    ):
        everyone[name] = User(username=name, full_name=f"Test {name}", role=role, password_hash=password)
    everyone["hv2"].classes.append(group)
    everyone["locked"].classes.append(group)
    everyone["outsider"].classes.append(ClassGroup(code="CTDL-01", name="Lớp CTDL 01"))
    db.add_all(everyone.values())
    db.commit()
    return everyone


@pytest.fixture
def api(client, people):
    return {name: Api(client, user) for name, user in people.items() if name != "locked"}


@pytest.fixture
def make_set(db, people):
    """Tạo thẳng trong CSDL một bộ đã xong, để không phải gọi mô hình."""

    def make(owner="lecturer", published=True, role=None, class_name="student", title="Bộ 1", cards=6):
        course = db.scalar(select(Course)) or Course(code="C1", name="Học phần")
        db.add(course)
        db.flush()
        document = Document(
            course_id=course.id, title="Giáo trình", author="A", kind="giao_trinh", license_note="x",
            created_by=people[owner].id,
        )
        db.add(document)
        db.flush()
        version = DocumentVersion(
            document_id=document.id, version_no=1, file_path="x.pdf", file_type="pdf", sha256="0" * 64,
            status="ready", uploaded_by=people[owner].id,
        )
        db.add(version)
        db.flush()
        document.current_version_id = version.id
        class_id = None if role else people[class_name].classes[0].id
        db.add(DocumentAccess(document_id=document.id, role=role, class_id=class_id))
        study_set = StudySet(
            version_id=version.id, title=title, page_from=1, page_to=6, target=6, status="ready",
            published=published, created_by=people[owner].id,
        )
        db.add(study_set)
        db.flush()
        db.add_all(StudyCard(set_id=study_set.id, page_no=i, term=t, description=d) for i, (t, d) in enumerate(FACTS[:cards], 1))
        db.commit()
        return study_set.id

    return make


def attempt(api, set_id, wrong=0):
    """Làm hết bộ, cố ý sai `wrong` câu đầu."""
    detail = api("GET", f"/study/sets/{set_id}").json()
    answers = [(q["correct"] + (i < wrong)) % 4 for i, q in enumerate(detail["quiz"])]
    body = {"card_ids": [card["id"] for card in detail["cards"]], "answers": answers}
    return api("POST", f"/study/sets/{set_id}/attempts", json=body)


# ---------- Lưu kết quả ----------


def test_server_grades_the_answers(api, db, make_set):
    set_id = make_set()
    response = attempt(api["student"], set_id, wrong=2)
    assert response.status_code == 201, response.text
    total = response.json()["total"]
    assert total >= 4 and response.json()["correct"] == total - 2
    saved = db.scalars(select(StudyAttempt)).one()
    assert (saved.correct, saved.total) == (total - 2, total)


def test_only_students_who_can_open_the_set_are_saved(api, db, make_set):
    set_id = make_set()
    for name in ("lecturer", "admin"):  # người dạy làm thử thì không tính
        assert attempt(api[name], set_id).status_code == 403
    body = {"card_ids": [], "answers": []}
    assert api["outsider"]("POST", f"/study/sets/{set_id}/attempts", json=body).status_code == 404
    draft = make_set(published=False)
    assert api["student"]("POST", f"/study/sets/{draft}/attempts", json=body).status_code == 404
    assert db.scalars(select(StudyAttempt)).all() == []


def test_bad_or_outdated_answers_are_refused(api, db, make_set):
    set_id = make_set()
    detail = api["student"]("GET", f"/study/sets/{set_id}").json()
    cards, count = [card["id"] for card in detail["cards"]], len(detail["quiz"])
    url = f"/study/sets/{set_id}/attempts"
    for answers in ([], [0] * (count - 1), [0] * (count + 1), [4] * count, [-1] * count):
        assert api["student"]("POST", url, json={"card_ids": cards, "answers": answers}).status_code == 422
    assert api["lecturer"]("DELETE", f"/study/sets/{set_id}/cards/{cards[0]}").status_code == 204
    assert api["student"]("POST", url, json={"card_ids": cards, "answers": [0] * count}).status_code == 409
    assert db.scalars(select(StudyAttempt)).all() == []


# ---------- Ai đã làm ----------


def test_progress_of_a_set(api, people, make_set):
    set_id = make_set()
    total = attempt(api["student"], set_id, wrong=3).json()["total"]
    attempt(api["student"], set_id, wrong=1)
    attempt(api["student"], set_id, wrong=2)

    row = api["lecturer"]("GET", "/stats/study-sets").json()[0]
    assert (row["id"], row["students"], row["done"]) == (set_id, 2, 1)  # tài khoản đã khoá không tính
    assert row["creator"] == people["lecturer"].full_name
    assert row["average"] == pytest.approx((total - 1) / total)

    waiting, done = api["lecturer"]("GET", f"/stats/study-sets/{set_id}").json()
    assert (waiting["username"], waiting["attempts"], waiting["best_total"], waiting["last_at"]) == ("hv2", 0, None, None)
    assert (done["username"], done["attempts"], done["best_correct"], done["best_total"]) == (
        "student", 3, total - 1, total,
    )  # fmt: skip
    assert done["classes"] == [people["student"].classes[0].code] and done["last_at"].endswith("Z")


def test_who_sees_which_sets(api, make_set):
    mine, other = make_set(), make_set(owner="gv2", title="Bộ của gv2")
    ids = {name: [row["id"] for row in api[name]("GET", "/stats/study-sets").json()] for name in ("lecturer", "gv2")}
    assert ids == {"lecturer": [mine], "gv2": [other]}
    for name in ("admin", "co"):
        assert [row["id"] for row in api[name]("GET", "/stats/study-sets").json()] == [other, mine]
        assert api[name]("GET", f"/stats/study-sets/{mine}").status_code == 200
    assert api["gv2"]("GET", f"/stats/study-sets/{mine}").status_code in (403, 404)
    for path in ("study-sets", f"study-sets/{mine}", "assignments"):
        assert api["student"]("GET", f"/stats/{path}").status_code == 403


def test_lecturer_sees_other_classes_only_after_they_did_it(api, make_set):
    """Tài liệu mở cho mọi học viên: không liệt kê cho giảng viên tên học viên lớp khác chưa làm."""
    set_id = make_set(role="student")

    def names(who):
        return {row["username"] for row in api[who]("GET", f"/stats/study-sets/{set_id}").json()}

    assert names("lecturer") == {"student", "hv2"}
    assert names("admin") == {"student", "hv2", "outsider"}
    attempt(api["outsider"], set_id)
    assert names("lecturer") == {"student", "hv2", "outsider"}


def test_drafts_appear_only_with_results(api, make_set):
    set_id = make_set(published=False)
    assert api["lecturer"]("GET", "/stats/study-sets").json() == []
    publish = {"published": True}
    assert api["lecturer"]("PATCH", f"/study/sets/{set_id}", json=publish).status_code == 200
    attempt(api["student"], set_id)
    assert api["lecturer"]("PATCH", f"/study/sets/{set_id}", json={"published": False}).status_code == 200
    row = api["lecturer"]("GET", "/stats/study-sets").json()[0]
    assert (row["published"], row["students"], row["done"]) == (False, 1, 1)


def test_sets_without_a_quiz_are_left_out(api, make_set):
    make_set(cards=3)
    assert api["lecturer"]("GET", "/stats/study-sets").json() == []


def test_deleting_a_set_deletes_its_results(api, db, make_set):
    set_id = make_set()
    attempt(api["student"], set_id)
    assert api["lecturer"]("DELETE", f"/study/sets/{set_id}").status_code == 204
    assert db.scalars(select(StudyAttempt)).all() == []


def test_student_with_results_is_locked_not_deleted(api, people, make_set):
    attempt(api["student"], make_set())
    assert api["admin"]("DELETE", f"/admin/users/{people['student'].id}").status_code == 409


def test_viewers_match_the_library_rule(db, people, make_set):
    """Hai chiều của cùng một quy tắc quyền phải cho cùng kết quả."""
    make_set()
    make_set(role="student")
    make_set(class_name="outsider")
    documents = set(db.scalars(select(Document.id)))
    viewers = students_who_can_view(db, documents)
    for name in ("student", "hv2", "outsider"):
        user = people[name]
        allowed = set(db.scalars(select(Document.id).where(can_view_clause(user))))
        assert {document for document, ids in viewers.items() if user.id in ids} == allowed
    assert not any(people["locked"].id in ids for ids in viewers.values())


# ---------- Ai đã giao việc gì ----------


def test_assignments(api, people):
    due = (datetime.now(UTC) + timedelta(days=1)).isoformat()

    def send(who, title, **target):
        response = api[who]("POST", "/notices", data={"title": title, "body": "Nội dung riêng", "due_at": due} | target)
        assert response.status_code == 201, response.text
        return response.json()["id"]

    first = send("lecturer", "Làm bài 1", class_ids=[people["student"].classes[0].id])
    send("admin", "Họp", user_ids=[people["gv2"].id])
    assert api["student"]("POST", f"/notices/{first}/step", json={"step": "done"}).status_code == 204

    everything = api["admin"]("GET", "/stats/assignments").json()
    assert everything["total"] == 2
    assert [(item["title"], item["sender"]) for item in everything["items"]] == [
        ("Họp", people["admin"].full_name),
        ("Làm bài 1", people["lecturer"].full_name),
    ]
    item = everything["items"][1]
    assert (item["recipients"], item["read"], item["done"]) == (2, 1, 1)
    assert "body" not in item  # chỉ nêu tên việc, nội dung vẫn chỉ người trong cuộc đọc được
    assert [i["title"] for i in api["lecturer"]("GET", "/stats/assignments").json()["items"]] == ["Làm bài 1"]
    assert api["gv2"]("GET", "/stats/assignments").json() == {"items": [], "total": 0}
    assert api["admin"]("GET", "/stats/assignments?page=2").json() == {"items": [], "total": 2}
