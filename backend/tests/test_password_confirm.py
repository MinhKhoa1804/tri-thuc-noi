"""Giới hạn số lần nhập lại mật khẩu, và đặt lại mật khẩu quản trị viên tối cao trên máy chủ."""

import pytest

from app.core.security import LOCKED, verify_password
from app.modules.auth import router
from app.modules.auth.login_guard import MAX_ATTEMPTS, WINDOW_SECONDS, LoginGuard
from app.modules.auth.models import User
from scripts import dat_lai_admin
from scripts.seed import ADMIN_PASSWORD
from tests.conftest import PASSWORD
from tests.test_library import Api

NEW = "mat-khau-moi-1"


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock(monkeypatch):
    clock = Clock()
    monkeypatch.setattr(router, "password_guard", LoginGuard(clock))
    return clock


@pytest.fixture
def api(client, db, users):
    users["co"] = User(username="co", full_name="co", role="co_admin", password_hash=users["admin"].password_hash)
    db.add(users["co"])
    db.commit()
    return {name: Api(client, user) for name, user in users.items()}


def change(api, current="sai", new=NEW):
    return api("POST", "/auth/password", json={"current_password": current, "new_password": new})


def transfer(api, users, password="sai"):
    return api("POST", "/admin/transfer", json={"user_id": users["co"].id, "password": password})


def login(client, username, password):
    return client.post("/api/auth/login", json={"username": username, "password": password})


def test_password_change_is_limited(api, db, users, clock):
    student = api["student"]
    assert [change(student).status_code for _ in range(MAX_ATTEMPTS)] == [422] * MAX_ATTEMPTS
    blocked = change(student, PASSWORD)
    assert blocked.status_code == 429
    assert "15 phút" in blocked.json()["detail"] and int(blocked.headers["Retry-After"]) > 0
    db.refresh(users["student"])
    assert verify_password(PASSWORD, users["student"].password_hash)
    assert change(api["lecturer"], PASSWORD).status_code == 200  # người khác không bị ảnh hưởng
    clock.now += WINDOW_SECONDS + 1
    assert change(student, PASSWORD).status_code == 200


def test_transfer_and_password_change_share_one_limit(api, db, users, clock):
    """Nếu đếm riêng từng chức năng thì kẻ dò được gấp đôi số lần."""
    codes = [change(api["admin"]).status_code for _ in range(MAX_ATTEMPTS - 1)]
    codes.append(transfer(api["admin"], users).status_code)
    assert codes == [422] * MAX_ATTEMPTS
    assert transfer(api["admin"], users, PASSWORD).status_code == 429
    db.refresh(users["admin"])
    assert users["admin"].role == "admin"
    clock.now += WINDOW_SECONDS + 1
    assert transfer(api["admin"], users, PASSWORD).status_code == 204


def test_login_and_confirm_are_counted_apart(client, api, users, clock):
    for _ in range(MAX_ATTEMPTS + 1):
        login(client, "student", "sai")
        change(api["lecturer"])
    assert login(client, "student", PASSWORD).status_code == 429
    assert change(api["student"], PASSWORD).status_code == 200
    assert change(api["lecturer"], PASSWORD).status_code == 429
    assert login(client, "lecturer", PASSWORD).status_code == 200


def test_right_password_clears_earlier_mistakes(api, clock, users):
    """Chuyển quyền đúng mật khẩu nhưng sai người nhận vẫn là đã nhập đúng."""
    for _ in range(2):
        for _ in range(MAX_ATTEMPTS - 1):
            assert change(api["admin"]).status_code == 422
        body = {"user_id": 999, "password": PASSWORD}
        assert api["admin"]("POST", "/admin/transfer", json=body).status_code == 409


@pytest.fixture
def typed(monkeypatch):
    """Giả lập những gì người dùng gõ trên cửa sổ lệnh."""

    def set_answers(*answers):
        queue = list(answers)
        monkeypatch.setattr(dat_lai_admin, "getpass", lambda _: queue.pop(0))

    return set_answers


@pytest.mark.parametrize("stored", [None, LOCKED])
def test_reset_admin(client, db, users, typed, capsys, stored):
    if stored:
        users["admin"].password_hash = stored
        db.commit()
    old_session = Api(client, users["admin"])
    others = {name: users[name].password_hash for name in ("lecturer", "student")}
    typed(NEW, NEW)
    assert dat_lai_admin.reset_admin(db) == "admin"
    assert login(client, "admin", NEW).status_code == 200
    assert login(client, "admin", PASSWORD).status_code == 401
    assert old_session("GET", "/auth/me").status_code == 401
    assert {name: users[name].password_hash for name in others} == others
    assert NEW not in capsys.readouterr().out


@pytest.mark.parametrize("answers", [("ngan", "ngan"), (NEW, NEW + "x"), (ADMIN_PASSWORD, ADMIN_PASSWORD), ("ắ" * 40,) * 2])
def test_reset_admin_refuses_bad_input(db, users, typed, answers):
    before = users["admin"].password_hash
    typed(*answers)
    with pytest.raises(ValueError):
        dat_lai_admin.reset_admin(db)
    db.refresh(users["admin"])
    assert users["admin"].password_hash == before


def test_reset_needs_exactly_one_admin(db, typed):
    typed()
    with pytest.raises(ValueError, match="0 quản trị viên"):
        dat_lai_admin.reset_admin(db)
