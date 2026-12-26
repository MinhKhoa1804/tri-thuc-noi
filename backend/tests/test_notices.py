"""Test thông báo: ai gửi được cho ai, việc khẩn lên đầu, tình trạng người nhận."""

from datetime import UTC, datetime, timedelta

import pytest

from app.core.security import LOCKED
from app.modules.auth.models import ClassGroup, User
from app.modules.library import storage
from app.modules.notices.models import Notice
from tests.test_library import PDF, Api


def later(hours=24):
    return (datetime.now(UTC) + timedelta(hours=hours)).isoformat()


@pytest.fixture
def people(db, users):
    """Lớp KTLT-01: admin, lecturer, student, hv2. Lớp CTDL-01: outsider. Ngoài ra có co_admin và một người bị khoá."""
    password_hash = users["admin"].password_hash
    everyone = dict(users)
    group = users["student"].classes[0]
    users["lecturer"].classes.append(group)
    users["admin"].classes.append(group)  # như dữ liệu mẫu: quản trị viên nằm trong lớp
    for name, role, password in (
        ("hv2", "student", password_hash),
        ("outsider", "student", password_hash),
        ("co", "co_admin", password_hash),
        ("locked", "student", LOCKED),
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
def class_id(people):
    return people["student"].classes[0].id


def send(api, *, file=None, **fields):
    data = {"title": "Nộp báo cáo", "body": "Nộp bản PDF", "due_at": later()} | fields
    data = {key: value for key, value in data.items() if value is not None}
    return api("POST", "/notices", data=data, files={"file": file} if file else None)


def titles(api):
    return [item["title"] for item in api("GET", "/notices").json()["items"]]


# ---------- Ai gửi được cho ai ----------


def test_lecturer_sends_to_own_class_only(api, people, class_id):
    response = send(api["lecturer"], class_ids=[class_id])
    assert response.status_code == 201, response.text
    assert (response.json()["recipients"], response.json()["audience"]) == (2, "KTLT-01")
    assert titles(api["student"]) == titles(api["hv2"]) == ["Nộp báo cáo"]
    assert titles(api["outsider"]) == titles(api["lecturer"]) == titles(api["admin"]) == []

    other = people["outsider"].classes[0].id
    assert send(api["lecturer"], class_ids=[class_id, other]).status_code == 422
    assert send(api["lecturer"], user_ids=[people["outsider"].id]).status_code == 422
    assert send(api["lecturer"], user_ids=[people["admin"].id]).status_code == 422
    assert send(api["lecturer"], to_all=True).status_code == 403
    assert titles(api["outsider"]) == []


@pytest.mark.parametrize("sender", ["admin", "co"])
def test_admins_send_to_everyone(api, sender):
    assert send(api[sender], to_all=True).json()["recipients"] == 5  # trừ mình và người bị khoá
    assert titles(api["outsider"]) == ["Nộp báo cáo"]
    assert titles(api[sender]) == []


def test_student_cannot_send(api, class_id):
    assert send(api["student"], class_ids=[class_id]).status_code == 403
    assert api["student"]("GET", "/notices/targets").status_code == 403
    assert api["student"]("GET", "/notices/sent").status_code == 403


def test_person_chosen_twice_gets_one_notice(api, people, class_id):
    response = send(api["lecturer"], class_ids=[class_id], user_ids=[people["student"].id])
    assert (response.json()["recipients"], response.json()["audience"]) == (2, "KTLT-01, 1 người chọn riêng")
    assert titles(api["student"]) == ["Nộp báo cáo"]


def test_targets_match_what_sending_allows(api, people, class_id):
    mine = api["lecturer"]("GET", "/notices/targets").json()
    assert mine["can_send_all"] is False
    assert [group["id"] for group in mine["classes"]] == [class_id]
    assert {person["username"] for person in mine["people"]} == {"student", "hv2"}
    everyone = api["admin"]("GET", "/notices/targets").json()
    assert everyone["can_send_all"] is True
    assert {person["username"] for person in everyone["people"]} == {"lecturer", "student", "hv2", "outsider", "co"}


# ---------- Dữ liệu bắt buộc ----------


@pytest.mark.parametrize(
    "fields",
    [
        {"title": "  "},
        {"body": None},
        {"body": "   "},
        {"due_at": None},
        {"due_at": "2026-12-30T10:00:00"},  # thiếu múi giờ thì không biết là mấy giờ
        {"due_at": later(-1)},
        {"class_ids": None},
    ],
)
def test_incomplete_notice_is_not_sent(api, db, class_id, fields):
    assert send(api["lecturer"], **({"class_ids": [class_id]} | fields)).status_code == 422
    assert db.query(Notice).count() == 0


def test_due_time_is_stored_as_utc(api, class_id):
    due = datetime.now(UTC).replace(microsecond=0) + timedelta(days=2)
    vietnam = due.astimezone().isoformat()
    sent = send(api["lecturer"], class_ids=[class_id], due_at=vietnam).json()
    assert sent["due_at"] == due.isoformat().replace("+00:00", "Z")


# ---------- Thứ tự ----------


def test_urgent_and_unfinished_comes_first(api, class_id):
    for title, hours, urgent in (("Khẩn B", 48, True), ("Khẩn A", 5, True), ("Thường 1", 1, False), ("Thường 2", 90, False)):
        assert send(api["lecturer"], class_ids=[class_id], title=title, due_at=later(hours), urgent=urgent).status_code == 201
    # Khẩn: hạn gần trước. Thường: mới gửi trước, dù hạn gần hơn cũng không vượt tin khẩn
    assert titles(api["student"]) == ["Khẩn A", "Khẩn B", "Thường 2", "Thường 1"]

    first = api["student"]("GET", "/notices").json()["items"][0]
    api["student"]("POST", f"/notices/{first['id']}/step", json={"step": "received"})
    assert titles(api["student"])[0] == "Khẩn A"  # mới nhận, chưa xong thì vẫn ở trên
    api["student"]("POST", f"/notices/{first['id']}/step", json={"step": "done"})
    assert titles(api["student"]) == ["Khẩn B", "Thường 2", "Thường 1", "Khẩn A"]
    assert titles(api["hv2"])[0] == "Khẩn A"  # người khác chưa xong thì không đổi


# ---------- Tình trạng ----------


def test_bell_counts(api, class_id):
    urgent = send(api["lecturer"], class_ids=[class_id], urgent=True).json()["id"]
    send(api["lecturer"], class_ids=[class_id])
    bell = lambda: api["student"]("GET", "/notices/unread").json()  # noqa: E731
    assert bell() == {"unread": 2, "urgent": 1}
    api["student"]("POST", f"/notices/{urgent}/step", json={"step": "read"})
    assert bell() == {"unread": 1, "urgent": 1}
    api["student"]("POST", f"/notices/{urgent}/step", json={"step": "done"})
    assert bell() == {"unread": 1, "urgent": 0}


def test_done_fills_earlier_steps_and_keeps_first_time(api, class_id):
    notice = send(api["lecturer"], class_ids=[class_id]).json()["id"]
    assert api["student"]("POST", f"/notices/{notice}/step", json={"step": "done"}).status_code == 204
    before = api["student"]("GET", "/notices").json()["items"][0]
    assert before["read_at"] and before["received_at"] and before["done_at"]
    api["student"]("POST", f"/notices/{notice}/step", json={"step": "read"})
    assert api["student"]("GET", "/notices").json()["items"][0] == before


def test_sender_sees_who_has_not_finished(api, class_id):
    notice = send(api["lecturer"], class_ids=[class_id]).json()["id"]
    api["student"]("POST", f"/notices/{notice}/step", json={"step": "done"})
    summary = api["lecturer"]("GET", "/notices/sent").json()["items"][0]
    assert [summary[key] for key in ("recipients", "read", "received", "done")] == [2, 1, 1, 1]
    rows = api["lecturer"]("GET", f"/notices/{notice}/recipients").json()
    assert [(row["username"], row["done_at"] is not None) for row in rows] == [("hv2", False), ("student", True)]


def test_others_cannot_see_or_mark(api, class_id):
    notice = send(api["lecturer"], class_ids=[class_id], file=("a.pdf", PDF)).json()["id"]
    assert api["outsider"]("POST", f"/notices/{notice}/step", json={"step": "done"}).status_code == 404
    assert api["outsider"]("GET", f"/notices/{notice}/file").status_code == 404
    assert api["admin"]("GET", f"/notices/{notice}/recipients").status_code == 404
    assert api["admin"]("GET", "/notices/sent").json() == {"items": [], "total": 0}


# ---------- Tệp đính kèm ----------


def test_attachment(api, class_id):
    sent = send(api["lecturer"], class_ids=[class_id], file=("..\\..\\Đề bài.pdf", PDF)).json()
    assert sent["file_name"] == "Đề bài.pdf"
    for name in ("student", "lecturer"):
        response = api[name]("GET", f"/notices/{sent['id']}/file")
        assert (response.status_code, response.content) == (200, PDF)
    plain = send(api["lecturer"], class_ids=[class_id]).json()
    assert api["student"]("GET", f"/notices/{plain['id']}/file").status_code == 404


def test_rejected_notice_leaves_no_file(api, class_id):
    assert send(api["lecturer"], class_ids=[class_id], file=("a.exe", b"MZ")).status_code == 415
    assert send(api["lecturer"], class_ids=[class_id], file=("a.pdf", b"khong phai pdf")).status_code == 415
    assert send(api["lecturer"], class_ids=[class_id + 99], file=("a.pdf", PDF)).status_code == 422
    assert not [path for path in storage.settings.storage_dir.rglob("*") if path.is_file()]
