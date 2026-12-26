"""Test quản trị viên tối cao và đồng quản trị viên."""

import pytest

from app.core.security import LOCKED, hash_password
from app.modules.auth.admin import keep_one_admin
from app.modules.auth.models import User
from tests.conftest import PASSWORD
from tests.test_admin import NEW
from tests.test_library import Api


@pytest.fixture
def people(client, db, users):
    """admin, lecturer, student và hai đồng quản trị viên co1, co2."""
    everyone = dict(users)
    for name in ("co1", "co2"):
        everyone[name] = User(
            username=name, full_name=name, role="co_admin", password_hash=users["admin"].password_hash
        )
    db.add_all(everyone.values())
    db.commit()
    return everyone


@pytest.fixture
def api(client, people):
    return {name: Api(client, user) for name, user in people.items()}


def roles(db):
    db.expire_all()
    return {user.username: user.role for user in db.query(User)}


def test_co_admin_manages_everyone_else(api, people):
    co = api["co1"]
    created = co("POST", "/admin/users", json=NEW)
    assert created.status_code == 201
    url = f"/admin/users/{created.json()['id']}"
    assert co("PATCH", url, json={"role": "lecturer", "password": "mat-khau-khac"}).status_code == 200
    assert co("PATCH", url, json={"locked": True}).status_code == 200
    assert co("DELETE", url).status_code == 204
    assert co("POST", "/admin/classes", json={"code": "L2", "name": "Lớp 2"}).status_code == 201
    assert co("POST", "/courses", json={"code": "C2", "name": "Học phần 2", "chapters": []}).status_code == 201
    assert co("GET", "/stats/overview").status_code == 200
    assert co("GET", "/qa-logs").status_code == 200
    assert co("GET", "/admin/users?role=co_admin").json()["total"] == 2


def test_co_admin_sees_and_manages_private_documents(api):
    course = api["co1"]("POST", "/courses", json={"code": "C1", "name": "Học phần", "chapters": []}).json()
    url = f"/documents/{api['lecturer'].upload(course['id']).json()['id']}"
    assert api["student"]("GET", url).status_code in (403, 404)
    assert api["co1"]("GET", url).json()["can_manage"] is True
    assert api["co1"]("DELETE", url).status_code == 204


@pytest.mark.parametrize("target", ["admin", "co2"])
@pytest.mark.parametrize("body", [{"full_name": "X"}, {"password": "mat-khau-moi"}, {"locked": True}, {"role": "student"}])
def test_co_admin_cannot_touch_other_admins(api, db, people, target, body):
    before = roles(db)
    url = f"/admin/users/{people[target].id}"
    assert api["co1"]("PATCH", url, json=body).status_code == 403
    assert api["co1"]("DELETE", url).status_code == 403
    assert roles(db) == before and people[target].password_hash != LOCKED


def test_co_admin_cannot_raise_anyone(api, db, people):
    co, me = api["co1"], f"/admin/users/{people['co1'].id}"
    assert co("POST", "/admin/users", json=NEW | {"role": "co_admin"}).status_code == 403
    assert co("PATCH", f"/admin/users/{people['student'].id}", json={"role": "co_admin"}).status_code == 403
    assert co("PATCH", me, json={"role": "admin"}).status_code == 409
    assert co("POST", "/admin/transfer", json={"user_id": people["co1"].id, "password": PASSWORD}).status_code == 403
    assert co("PATCH", me, json={"full_name": "Tên mới", "role": "co_admin"}).status_code == 200
    assert list(roles(db).values()).count("admin") == 1


def test_admin_adds_and_removes_co_admin(api, people):
    admin, url = api["admin"], f"/admin/users/{people['student'].id}"
    assert admin("PATCH", url, json={"role": "co_admin"}).json()["role"] == "co_admin"
    assert admin("PATCH", url, json={"role": "student"}).json()["role"] == "student"
    assert admin("DELETE", f"/admin/users/{people['co2'].id}").status_code == 204
    # Không tạo được người tối cao thứ hai
    assert admin("PATCH", url, json={"role": "admin"}).status_code == 409
    assert admin("POST", "/admin/users", json=NEW | {"role": "admin"}).status_code == 409


def test_transfer(api, db, people):
    admin, url = api["admin"], "/admin/transfer"
    body = {"user_id": people["co1"].id, "password": PASSWORD}
    before = roles(db)
    assert admin("POST", url, json=body | {"password": "sai"}).status_code == 422
    for name in ("student", "admin"):
        assert admin("POST", url, json=body | {"user_id": people[name].id}).status_code == 409
    assert admin("POST", url, json=body | {"user_id": 999}).status_code == 409
    assert admin("PATCH", f"/admin/users/{people['co2'].id}", json={"locked": True}).status_code == 200
    assert admin("POST", url, json=body | {"user_id": people["co2"].id}).status_code == 409
    assert roles(db) == before

    assert admin("POST", url, json=body).status_code == 204
    assert roles(db) == before | {"admin": "co_admin", "co1": "admin"}
    # Có hiệu lực ngay, không cần đăng nhập lại
    assert admin("POST", url, json=body).status_code == 403
    assert api["co1"]("PATCH", f"/admin/users/{people['admin'].id}", json={"full_name": "Cũ"}).status_code == 200


def test_old_database_keeps_first_usable_admin(db):
    password = hash_password(PASSWORD)
    for name, stored in (("a", LOCKED), ("b", password), ("c", password)):
        db.add(User(username=name, full_name=name, role="admin", password_hash=stored))
        db.flush()
    keep_one_admin(db)
    keep_one_admin(db)  # chạy lại không đổi gì
    assert roles(db) == {"a": "co_admin", "b": "admin", "c": "co_admin"}
