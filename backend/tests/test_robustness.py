"""Các lỗi tìm được khi rà soát toàn bộ ứng dụng: dữ liệu lạ, hai yêu cầu cùng lúc, chuyển máy."""

import numpy as np
import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.contracts import Chunk
from app.core.security import hash_password
from app.modules.auth.login_guard import MAX_ATTEMPTS
from app.modules.auth.models import User
from app.modules.rag import index as rag
from app.modules.rag import pipeline
from app.modules.rag.vector_store import VectorStore
from tests.conftest import PASSWORD
from tests.test_library import Api

HUGE = 10**20  # lớn hơn số nguyên mà CSDL chứa được


@pytest.mark.parametrize(
    "path",
    [
        f"/documents/{HUGE}", f"/documents?course_id={HUGE}", f"/ingest/versions/{HUGE}/pages/1",
        f"/conversations/{HUGE}", f"/study/sets/{HUGE}", f"/notices?page={HUGE}", f"/notices?page={2**63 - 1}", f"/admin/users?page={HUGE}",
    ],
)  # fmt: skip
def test_huge_numbers_are_the_senders_fault(client, users, path):
    reply = Api(client, users["admin"])("GET", path)
    assert reply.status_code == 422 and "số quá lớn" in reply.json()["detail"]


def test_broken_characters_are_rejected(client, users):
    """Một nửa của biểu tượng cảm xúc: JSON cho phép viết, nhưng không lưu thành UTF-8 được."""
    headers = {"Content-Type": "application/json"}
    login = client.post("/api/auth/login", content=b'{"username": "\\ud800", "password": "x"}', headers=headers)
    assert login.status_code == 422
    body = b'{"email": "", "phone": "", "bio": "\\ud800"}'
    headers |= Api(client, users["student"]).headers
    assert client.put("/api/auth/profile", content=body, headers=headers).status_code == 422


def test_username_ignores_case(client, users):
    """Bàn phím điện thoại hay tự viết hoa chữ đầu."""
    for name in ("student", "Student", " STUDENT "):
        reply = client.post("/api/auth/login", json={"username": name, "password": PASSWORD})
        assert reply.status_code == 200, name


def test_changing_case_gives_no_extra_attempts(client, users):
    def attempt(name):
        return client.post("/api/auth/login", json={"username": name, "password": "sai"}).status_code

    assert [attempt("student" if i % 2 else "STUDENT") for i in range(MAX_ATTEMPTS)] == [401] * MAX_ATTEMPTS
    assert attempt("Student") == 429


@pytest.mark.parametrize("keyword", ["đức anh", "ĐỨC ANH", "duc anh", "Đức  Anh", "gv_da"])
def test_find_user_with_or_without_accents(client, users, db, keyword):
    db.add(User(username="gv_da", full_name="Nguyễn Đức Anh", role="lecturer", password_hash=hash_password("x")))
    db.commit()
    found = Api(client, users["admin"])("GET", "/admin/users", params={"q": keyword}).json()
    assert [user["username"] for user in found["items"]] == ["gv_da"] and found["total"] == 1


def test_first_profile_saved_twice_at_once(client, users, monkeypatch):
    """Yêu cầu kia vừa tạo xong hồ sơ thì lần ghi này đụng khoá chính: phải lưu lại chứ không báo lỗi."""
    real_commit, calls = Session.commit, []

    def commit(self):
        calls.append(1)
        if len(calls) == 1:
            raise IntegrityError("INSERT", {}, Exception("UNIQUE"))
        real_commit(self)

    monkeypatch.setattr(Session, "commit", commit)
    saved = Api(client, users["student"])("PUT", "/auth/profile", json={"email": "", "phone": "", "bio": "mới"})
    assert saved.status_code == 200 and saved.json()["bio"] == "mới" and len(calls) == 2


@pytest.mark.parametrize(
    ("saved_with", "kept"),
    [
        (r"D:\du an cu\data\models\{name}", True),
        ("/srv/app/models/{name}", True),
        ("{name}", True),
        ("mo-hinh-khac", False),
    ],
)
def test_vectors_survive_moving_to_another_machine(saved_with, kept):
    """Đường dẫn mô hình khác nhau giữa các máy; chỉ đổi mô hình hay cỡ đoạn mới phải nhúng lại."""
    model, _, sizes = rag._signature().partition("|")
    store = VectorStore(f"{saved_with.format(name=model)}|{sizes}")
    store.add([Chunk(0, 1, 1, "đoạn")], np.ones((1, 2)))
    store.save(rag.settings.index_dir)

    rag.load()
    assert len(rag._store) == (1 if kept else 0)
    assert rag._store.signature == rag._signature()


@pytest.mark.parametrize("question", ["?", "...", "😀😀", "\u200b\u202e"])
def test_question_without_words_never_reaches_the_model(monkeypatch, question):
    """Trước đây "?" vẫn chiếm LLM 30-60 giây, người khác phải chờ."""
    monkeypatch.setattr(rag, "retrieve", lambda *args: pytest.fail("không được tìm học liệu"))
    assert pipeline.retrieve(question, {1}) == []
