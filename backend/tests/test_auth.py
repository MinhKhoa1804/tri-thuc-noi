"""Test đăng nhập, JWT và phân quyền theo vai trò."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi import HTTPException

from app.contracts import Role
from app.core.config import settings
from app.core.security import ALGORITHM, create_access_token, hash_password, password_stamp, verify_password
from app.modules.auth.deps import require_role
from tests.conftest import PASSWORD


def _login(client, username, password=PASSWORD):
    return client.post("/api/auth/login", json={"username": username, "password": password})


def _bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_password_hash_is_salted_and_verifiable():
    first, second = hash_password("abc"), hash_password("abc")
    assert first != second and "abc" not in first
    assert verify_password("abc", first) and not verify_password("abd", first)


def test_password_over_72_bytes():
    with pytest.raises(ValueError):
        hash_password("x" * 73)
    assert verify_password("x" * 73, hash_password("x" * 72)) is False


def test_login_then_me(client, users):
    response = _login(client, "student")
    assert response.status_code == 200
    me = client.get("/api/auth/me", headers=_bearer(response.json()["access_token"]))
    assert me.status_code == 200
    body = me.json()
    assert body["username"] == "student" and body["role"] == "student"
    assert body["class_ids"] == [users["student"].classes[0].id]
    assert "password_hash" not in body


def test_wrong_password_and_unknown_user_look_the_same(client, users):
    wrong, unknown = _login(client, "student", "sai"), _login(client, "khong-co")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_me_requires_valid_token(client, users):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers=_bearer("linh-tinh")).status_code == 401


def test_expired_and_forged_tokens_are_rejected(client, users):
    claims = {"sub": str(users["admin"].id), "pwd": password_stamp(users["admin"].password_hash)}
    past = datetime.now(UTC) - timedelta(minutes=1)
    future = datetime.now(UTC) + timedelta(hours=1)
    expired = jwt.encode(claims | {"exp": past}, settings.jwt_secret, ALGORITHM)
    forged = jwt.encode(claims | {"exp": future}, "k" * 64, ALGORITHM)
    for token in (expired, forged):
        assert client.get("/api/auth/me", headers=_bearer(token)).status_code == 401


def test_deleted_user_token_stops_working(client, db, users):
    user = users["lecturer"]
    token = create_access_token(user.id, user.role, user.password_hash)
    db.delete(user)
    db.commit()
    assert client.get("/api/auth/me", headers=_bearer(token)).status_code == 401


def test_require_role(users):
    check = require_role(Role.LECTURER)
    assert check(users["lecturer"]) is users["lecturer"]
    assert check(users["admin"]) is users["admin"]  # admin luôn được phép
    with pytest.raises(HTTPException) as error:
        check(users["student"])
    assert error.value.status_code == 403


def test_validation_error_is_a_readable_string(client):
    response = client.post("/api/auth/login", json={"username": "student"})
    assert response.status_code == 422
    assert response.json() == {"detail": "Dữ liệu gửi lên thiếu hoặc không hợp lệ: password"}
