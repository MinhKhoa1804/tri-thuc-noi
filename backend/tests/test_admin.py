"""Test quản trị tài khoản, lớp và tự đổi mật khẩu."""

import pytest
from sqlalchemy import select

from app.modules.analytics.models import AccessLog
from app.modules.auth import admin as admin_api
from app.modules.auth.models import ClassGroup, User
from app.modules.library.models import Course, Document, DocumentAccess
from tests.conftest import PASSWORD
from tests.test_library import Api

NEW = {"username": "hv21", "full_name": "Học viên 21", "role": "student", "password": "mat-khau-moi"}


@pytest.fixture
def api(client, users):
    return {role: Api(client, user) for role, user in users.items()}


def login(client, username, password):
    return client.post("/api/auth/login", json={"username": username, "password": password})


def add_document(db, owner):
    course = Course(code="KTLT", name="Kỹ thuật lập trình")
    db.add(course)
    db.flush()
    document = Document(
        course_id=course.id, title="T", author="A", kind="slide", license_note="L", created_by=owner.id
    )
    db.add(document)
    db.commit()
    return document


@pytest.mark.parametrize("role", ["lecturer", "student"])
def test_only_admin(api, users, role):
    target = users["student"].id
    calls = [
        ("GET", "/admin/users"), ("POST", "/admin/users"), ("PATCH", f"/admin/users/{target}"),
        ("DELETE", f"/admin/users/{target}"), ("GET", "/admin/classes"), ("POST", "/admin/classes"),
        ("PUT", "/admin/classes/1"), ("DELETE", "/admin/classes/1"), ("POST", "/admin/transfer"),
    ]  # fmt: skip
    for method, path in calls:
        body = {} if method in ("GET", "DELETE") else {"json": {"role": "admin"}}
        assert api[role](method, path, **body).status_code == 403, (method, path)


def test_create_user_then_login(api, client, users):
    class_id = users["student"].classes[0].id
    created = api["admin"]("POST", "/admin/users", json=NEW | {"class_ids": [class_id]})
    assert created.status_code == 201
    body = created.json()
    assert body["class_ids"] == [class_id] and body["locked"] is False and "password" not in str(body)
    assert login(client, "hv21", NEW["password"]).status_code == 200


def test_create_user_is_validated(api):
    admin = api["admin"]
    assert admin("POST", "/admin/users", json=NEW).status_code == 201
    assert admin("POST", "/admin/users", json=NEW | {"username": "HV21"}).status_code == 409
    for bad in (
        {"username": "có dấu"}, {"username": "ab"}, {"password": "ngan"}, {"password": "ậ" * 30},
        {"role": "root"}, {"full_name": "  "}, {"class_ids": [999]},
    ):  # fmt: skip
        assert admin("POST", "/admin/users", json=NEW | {"username": "hv22"} | bad).status_code == 422, bad


def test_list_filters_and_pages(api, db, users, monkeypatch):
    admin = api["admin"]
    db.add_all(User(username=f"hv{n:02}", password_hash="x", full_name=f"Bạn {n}", role="student") for n in range(5))
    db.commit()

    def names(query):
        body = admin("GET", f"/admin/users{query}").json()
        return [item["username"] for item in body["items"]], body["total"]

    assert names("?q=HV0")[1] == 5 and names("?q=%25") == ([], 0)  # % là ký tự thường
    assert names("?role=lecturer") == (["lecturer"], 1)
    assert names(f"?class_id={users['student'].classes[0].id}") == (["student"], 1)
    monkeypatch.setattr(admin_api, "PAGE_SIZE", 2)
    assert names("?q=hv0&page=3") == (["hv04"], 5)


def test_reset_password_and_lock_end_old_sessions(api, client, users):
    admin, student = api["admin"], api["student"]
    url = f"/admin/users/{users['student'].id}"
    assert student("GET", "/auth/me").status_code == 200

    assert admin("PATCH", url, json={"password": "mat-khau-moi"}).status_code == 200
    assert student("GET", "/auth/me").status_code == 401  # phiên cũ hết hiệu lực ngay
    token = login(client, "student", "mat-khau-moi").json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/auth/me", headers=headers).status_code == 200

    assert admin("PATCH", url, json={"locked": True}).json()["locked"] is True
    assert client.get("/api/auth/me", headers=headers).status_code == 401
    assert login(client, "student", "mat-khau-moi").status_code == 401 == login(client, "student", "!").status_code
    assert admin("PATCH", url, json={"locked": True, "password": "mat-khau-moi"}).status_code == 422
    assert admin("PATCH", url, json={"password": "mat-khau-moi"}).json()["locked"] is False
    assert login(client, "student", "mat-khau-moi").status_code == 200


def test_update_keeps_what_was_not_sent(api, users):
    url = f"/admin/users/{users['student'].id}"
    before = api["admin"]("PATCH", url, json={}).json()
    after = api["admin"]("PATCH", url, json={"full_name": "Tên mới", "class_ids": []}).json()
    assert after == before | {"full_name": "Tên mới", "class_ids": []}
    assert api["admin"]("PATCH", "/admin/users/999", json={}).status_code == 404


def test_admin_cannot_remove_themselves(api, users):
    admin, url = api["admin"], f"/admin/users/{users['admin'].id}"
    assert admin("PATCH", url, json={"locked": True}).status_code == 409
    assert admin("PATCH", url, json={"role": "student"}).status_code == 409
    assert admin("DELETE", url).status_code == 409
    assert admin("PATCH", url, json={"full_name": "Quản trị", "role": "admin"}).status_code == 200


def test_delete_user_keeps_history(api, db, users):
    admin = api["admin"]
    fresh = admin("POST", "/admin/users", json=NEW).json()["id"]
    assert admin("DELETE", f"/admin/users/{fresh}").status_code == 204
    db.add(AccessLog(user_id=users["student"].id, action="view"))
    db.commit()
    assert admin("DELETE", f"/admin/users/{users['student'].id}").status_code == 409
    assert db.get(User, users["student"].id) is not None


def test_document_owner_cannot_become_student(api, db, users):
    add_document(db, users["lecturer"])
    url = f"/admin/users/{users['lecturer'].id}"
    assert api["admin"]("PATCH", url, json={"role": "student"}).status_code == 409
    assert api["admin"]("PATCH", url, json={"role": "co_admin"}).status_code == 200


def test_classes(api, db, users):
    admin = api["admin"]
    old = users["student"].classes[0].id
    assert admin("GET", "/admin/classes").json() == [
        {"id": old, "code": "KTLT-01", "name": "Lớp KTLT 01", "member_count": 1}
    ]
    created = admin("POST", "/admin/classes", json={"code": "CTDL-01", "name": "Lớp CTDL"})
    assert created.status_code == 201 and created.json()["member_count"] == 0
    assert admin("POST", "/admin/classes", json={"code": "CTDL-01", "name": "X"}).status_code == 409
    url = f"/admin/classes/{created.json()['id']}"
    assert admin("PUT", url, json={"code": "KTLT-01", "name": "X"}).status_code == 409
    assert admin("PUT", url, json={"code": "CTDL-02", "name": "Mới"}).json()["code"] == "CTDL-02"

    document = add_document(db, users["lecturer"])
    rule = DocumentAccess(document_id=document.id, class_id=old, can_view=True)
    db.add(rule)
    db.commit()
    assert admin("DELETE", f"/admin/classes/{old}").status_code == 409  # đang được cấp quyền
    db.delete(rule)
    db.commit()
    assert admin("DELETE", f"/admin/classes/{old}").status_code == 204
    assert db.scalars(select(ClassGroup.code)).all() == ["CTDL-02"]
    assert admin("GET", "/admin/users?q=student").json()["items"][0]["class_ids"] == []  # tài khoản vẫn còn


def test_change_own_password(api, client, users):
    student = api["student"]
    wrong = student("POST", "/auth/password", json={"current_password": "sai", "new_password": "mat-khau-moi"})
    short = student("POST", "/auth/password", json={"current_password": PASSWORD, "new_password": "ngan"})
    assert wrong.status_code == short.status_code == 422
    done = student("POST", "/auth/password", json={"current_password": PASSWORD, "new_password": "mat-khau-moi"})
    assert done.status_code == 200
    assert student("GET", "/auth/me").status_code == 401  # token cũ
    headers = {"Authorization": f"Bearer {done.json()['access_token']}"}
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    assert login(client, "student", "mat-khau-moi").status_code == 200
