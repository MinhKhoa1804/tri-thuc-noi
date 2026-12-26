"""Mở máy chủ ra Internet: chặn dò mật khẩu, phục vụ giao diện, đổi mật khẩu mẫu."""

import csv

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.security import hash_password, verify_password
from app.core.web import serve_frontend
from app.modules.auth import login_guard, router
from app.modules.auth.login_guard import MAX_ATTEMPTS, WINDOW_SECONDS, LoginGuard
from scripts import mat_khau_mau
from tests.conftest import PASSWORD


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def guard(clock, monkeypatch):
    fresh = LoginGuard(clock)
    monkeypatch.setattr(router, "guard", fresh)
    return fresh


def _login(client, username="student", password="sai"):
    return client.post("/api/auth/login", json={"username": username, "password": password})


def test_too_many_wrong_passwords_block_even_the_right_one(client, users, guard, clock):
    assert [_login(client).status_code for _ in range(MAX_ATTEMPTS)] == [401] * MAX_ATTEMPTS
    blocked = _login(client, password=PASSWORD)
    assert blocked.status_code == 429
    assert "15 phút" in blocked.json()["detail"]
    assert int(blocked.headers["Retry-After"]) > 0
    assert _login(client, "lecturer", PASSWORD).status_code == 200  # người khác không bị ảnh hưởng
    clock.now += WINDOW_SECONDS + 1
    assert _login(client, password=PASSWORD).status_code == 200


def test_unknown_username_is_blocked_the_same_way(client, users, guard):
    """Nếu chỉ tài khoản có thật mới bị chặn thì kẻ dò biết được tên nào có thật."""
    codes = [_login(client, "khong-co").status_code for _ in range(MAX_ATTEMPTS + 1)]
    assert codes == [401] * MAX_ATTEMPTS + [429]


def test_success_clears_earlier_mistakes(client, users, guard):
    for _ in range(2):
        for _ in range(MAX_ATTEMPTS - 1):
            assert _login(client).status_code == 401
        assert _login(client, password=PASSWORD).status_code == 200


def test_old_names_are_dropped_when_table_is_full(guard, clock, monkeypatch):
    monkeypatch.setattr(login_guard, "MAX_NAMES", 3)
    for name in "abc":
        guard.try_enter(name)
    clock.now += WINDOW_SECONDS + 1
    guard.try_enter("d")
    assert list(guard._attempts) == ["d"]


@pytest.fixture
def site(tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<p>trang chính</p>", encoding="utf-8")
    (tmp_path / "ung-dung.webmanifest").write_text("{}", encoding="utf-8")
    (tmp_path / "assets" / "a.js").write_text("1", encoding="utf-8")
    app = FastAPI()

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    serve_frontend(app, tmp_path)
    return TestClient(app)


@pytest.mark.parametrize("path", ["/", "/study/5", "/search?q=con+tro"])
def test_react_addresses_return_main_page(site, path):
    response = site.get(path)
    assert response.status_code == 200
    assert "trang chính" in response.text
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == "no-cache"


def test_files_and_api_still_work(site):
    assert site.get("/api/health").json() == {"status": "ok"}
    assert site.get("/assets/a.js").headers["content-type"].startswith("text/javascript")
    assert site.get("/ung-dung.webmanifest").headers["content-type"].startswith("application/manifest+json")


@pytest.mark.parametrize("path", ["/api/khong-co", "/assets/khong-co.js", "/..%2f..%2fbi-mat.txt"])
def test_wrong_addresses_do_not_leak_or_pretend(site, tmp_path, path):
    (tmp_path.parent / "bi-mat.txt").write_text("bí mật", encoding="utf-8")
    response = site.get(path)
    assert "bí mật" not in response.text
    if not path.startswith("/.."):
        assert response.status_code == 404


def test_sample_passwords_are_found_and_replaced(db, users, tmp_path):
    users["admin"].password_hash = hash_password(mat_khau_mau.ADMIN_PASSWORD)
    users["student"].password_hash = hash_password(mat_khau_mau.STUDENT_PASSWORD)
    db.commit()
    found = mat_khau_mau.find_sample_users(db)
    assert [user.username for user in found] == ["admin", "student"]

    target = mat_khau_mau.replace_passwords(db, found, tmp_path)
    with target.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.reader(file))[1:]
    assert [row[0] for row in rows] == ["admin", "student"]
    for (_, _, password), user in zip(rows, found, strict=True):
        assert verify_password(password, user.password_hash)
    assert mat_khau_mau.find_sample_users(db) == []
    assert verify_password(PASSWORD, users["lecturer"].password_hash)  # mật khẩu đã tự đặt thì giữ nguyên
