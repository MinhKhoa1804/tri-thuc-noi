"""Cấu hình chung cho test: CSDL SQLite trong bộ nhớ, không đụng tới dữ liệu thật."""

import os
import sys
import zlib
from dataclasses import replace
from pathlib import Path

# Cho phép `import app...` khi chạy pytest từ thư mục backend/
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

os.environ["OFFICE_PREVIEW"] = "0"  # test không mở Word, PowerPoint của máy; đặt trước khi nạp app

import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.db import get_db
from app.core.init_db import create_tables
from app.core.security import hash_password
from app.main import app
from app.modules.auth import router as auth_router
from app.modules.auth.login_guard import LoginGuard
from app.modules.auth.models import ClassGroup, User
from app.modules.ingest import jobs
from app.modules.library import storage
from app.modules.rag import index as rag_index
from app.modules.rag.vector_store import VectorStore
from app.modules.search import service as search_service
from app.modules.search.bm25 import BM25Index

PASSWORD = "mat-khau-test"


@pytest.fixture(autouse=True)
def login_guard(monkeypatch):
    """Bộ đếm lần đăng nhập mới cho từng test, để test này không làm test khác bị chặn."""
    monkeypatch.setattr(auth_router, "guard", LoginGuard())
    monkeypatch.setattr(auth_router, "password_guard", LoginGuard())


@pytest.fixture(autouse=True)
def search_index(tmp_path, monkeypatch):
    """Chỉ mục tìm kiếm rỗng, lưu vào thư mục tạm, để test không đụng chỉ mục thật."""
    index = BM25Index()
    settings = replace(search_service.settings, index_dir=tmp_path / "index")
    monkeypatch.setattr(search_service, "settings", settings)
    monkeypatch.setattr(search_service, "_index", index)
    return index


class FakeEmbedder:
    """Mô hình giả cho test: mỗi từ là một chiều (băm vào 256 ô), nên chạy nhanh và luôn cho cùng kết quả."""

    def encode(self, texts):
        rows = np.zeros((len(texts), 256), dtype=np.float32)
        for row, text in zip(rows, texts, strict=True):
            for word in text.lower().split():
                row[zlib.crc32(word.strip(".,?").encode()) % 256] += 1
        return rows

    def encode_query(self, question):
        return self.encode([question])[0]


@pytest.fixture(autouse=True)
def vector_store(tmp_path, monkeypatch):
    """Kho vector rỗng trong thư mục tạm, dùng mô hình giả."""
    store = VectorStore()
    settings = replace(rag_index.settings, index_dir=tmp_path / "index")
    monkeypatch.setattr(rag_index, "settings", settings)
    monkeypatch.setattr(rag_index, "_store", store)
    monkeypatch.setattr(rag_index, "_embedder", FakeEmbedder())
    return store


@pytest.fixture
def db():
    """CSDL trống, tạo mới cho từng test."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    create_tables(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as session:
        yield session
    engine.dispose()


@pytest.fixture
def users(db):
    """Mỗi vai trò một người dùng giả; học viên thuộc lớp KTLT-01."""
    group = ClassGroup(code="KTLT-01", name="Lớp KTLT 01")
    password_hash = hash_password(PASSWORD)
    result = {
        role: User(username=role, password_hash=password_hash, full_name=f"Test {role}", role=role)
        for role in ("admin", "lecturer", "student")
    }
    result["student"].classes.append(group)
    db.add_all(result.values())
    db.commit()
    return result


@pytest.fixture
def client(db, tmp_path, monkeypatch):
    """Client gọi API, dùng CSDL và thư mục tệp tạm. Không chạy lifespan nên không tạo CSDL thật."""
    monkeypatch.setattr(
        storage, "settings", replace(storage.settings, storage_dir=tmp_path, max_upload_mb=1)
    )
    # Không xử lý nền trong test API: hàng đợi dùng CSDL thật. Test riêng ở test_ingest.py
    monkeypatch.setattr(jobs, "enqueue", lambda version_id: None)
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()
