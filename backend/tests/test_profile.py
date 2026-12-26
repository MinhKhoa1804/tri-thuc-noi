"""Test hồ sơ cá nhân: ai sửa được gì, và kiểm tra dữ liệu nhập."""

import pytest

from app.modules.auth.models import User, UserProfile
from tests.test_library import Api

FILLED = {"email": "hv@example.com", "phone": "+84 912 345 678", "bio": "Thích thuật toán"}
EMPTY = {"email": "", "phone": "", "bio": ""}


def test_profile_starts_empty_then_saves(client, users, db):
    me = Api(client, users["student"])
    first = me("GET", "/auth/profile").json()
    assert first == {
        "username": "student", "full_name": "Test student", "role": "student", "classes": ["Lớp KTLT 01"], **EMPTY,
    }  # fmt: skip
    assert me("PUT", "/auth/profile", json=FILLED).json() == first | FILLED
    assert me("GET", "/auth/profile").json() == first | FILLED
    assert me("PUT", "/auth/profile", json=EMPTY).json() == first  # xoá được thông tin đã điền
    assert db.query(UserProfile).count() == 1


def test_only_own_profile_and_only_extra_fields(client, users, db):
    body = FILLED | {"full_name": "Giả tên", "role": "admin", "user_id": users["admin"].id}
    saved = Api(client, users["student"])("PUT", "/auth/profile", json=body).json()
    assert (saved["full_name"], saved["role"]) == ("Test student", "student")
    assert Api(client, users["admin"])("GET", "/auth/profile").json()["email"] == ""
    assert client.get("/api/auth/profile").status_code == 401


@pytest.mark.parametrize(
    "wrong",
    [{"email": "khong-phai-email"}, {"email": "a b@c.vn"}, {"phone": "123"}, {"phone": "gọi tôi 0912345678"}, {"bio": "x" * 301}],
)
def test_invalid_values_are_rejected(client, users, db, wrong):
    response = Api(client, users["student"])("PUT", "/auth/profile", json=FILLED | wrong)
    assert response.status_code == 422 and isinstance(response.json()["detail"], str)
    assert db.query(UserProfile).count() == 0


def test_error_message_tells_what_to_fix(client, users):
    response = Api(client, users["student"])("PUT", "/auth/profile", json=FILLED | {"phone": "123"})
    assert response.json() == {"detail": "Số điện thoại phải có từ 8 đến 15 chữ số"}


def test_deleting_account_removes_profile(client, users, db):
    Api(client, users["student"])("PUT", "/auth/profile", json=FILLED)
    assert Api(client, users["admin"])("DELETE", f"/admin/users/{users['student'].id}").status_code == 204
    assert (db.query(UserProfile).count(), db.query(User).count()) == (0, 2)
