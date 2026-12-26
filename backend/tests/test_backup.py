"""Test sao lưu, phục hồi và khoá máy chủ, trên CSDL SQLite thật trong thư mục tạm."""

import hashlib
import json
import sqlite3
import zipfile
from dataclasses import replace
from datetime import datetime

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core import backup as module
from app.core.backup import BackupError, DataPaths, check_backup, create_backup, restore_backup
from app.core.init_db import create_tables
from app.core.instance_lock import AlreadyRunning, instance_lock
from app.modules.auth.models import User
from app.modules.library.models import Course, Document, DocumentVersion
from app.modules.notices.models import Notice


@pytest.fixture
def paths(tmp_path):
    paths = DataPaths(tmp_path / "app.db", tmp_path / "files", tmp_path / "index", tmp_path / "backups")
    with session(paths) as db:
        create_tables(db.get_bind())
        db.add(User(username="gv", password_hash="x", full_name="Giảng viên", role="lecturer"))
        db.add(Course(code="KTLT", name="Kỹ thuật lập trình"))
        db.commit()
    add_document(paths, "Giáo trình", "a", b"noi dung A")
    return paths


class session:
    """Mở CSDL ở `paths`, dùng xong thì đóng hẳn (Windows không cho thay tệp đang mở)."""

    def __init__(self, paths):
        self.engine = create_engine(f"sqlite:///{paths.database}")
        self.db = Session(self.engine)

    def __enter__(self):
        return self.db

    def __exit__(self, *_):
        self.db.close()
        self.engine.dispose()


def file_name(letter):
    return f"{letter * 2}/{letter * 32}.pdf"


def add_document(paths, title, letter, content):
    file = paths.files / file_name(letter)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(content)
    with session(paths) as db:
        document = Document(course_id=1, title=title, author="A", kind="slide", license_note="L", created_by=1)
        db.add(document)
        db.flush()
        db.add(
            DocumentVersion(
                document_id=document.id, version_no=1, file_path=file_name(letter), file_type="pdf",
                sha256=hashlib.sha256(content).hexdigest(), status="ready", uploaded_by=1,
            )
        )
        db.commit()


def delete_document(paths, title, letter):
    with session(paths) as db:
        document = db.scalar(select(Document).where(Document.title == title))
        for version in document.versions:
            db.delete(version)
        db.delete(document)
        db.commit()
    (paths.files / file_name(letter)).unlink()


def titles(paths):
    with session(paths) as db:
        return set(db.scalars(select(Document.title)))


def files(paths):
    return {p.relative_to(paths.files).as_posix() for p in paths.files.rglob("*") if p.is_file()}


def rewrite(archive, change):
    """Sửa nội dung bản sao lưu: `change` nhận và sửa từ điển {tên: bytes}."""
    with zipfile.ZipFile(archive) as source:
        entries = {name: source.read(name) for name in source.namelist()}
    change(entries)
    with zipfile.ZipFile(archive, "w") as target:
        for name, data in entries.items():
            target.writestr(name, data)


# ---------- Sao lưu rồi phục hồi ----------


def test_notice_attachment_is_backed_up(paths):
    file = paths.files / file_name("c")
    file.parent.mkdir(parents=True)
    file.write_bytes(b"dinh kem")
    with session(paths) as db:
        db.add(
            Notice(
                sender_id=1, title="T", body="B", due_at=datetime(2030, 1, 1), urgent=False, audience="KTLT-01",
                file_name="a.pdf", file_path=file_name("c"), file_sha256=hashlib.sha256(b"dinh kem").hexdigest(),
            )
        )
        db.commit()
    saved = create_backup(paths)
    assert saved.warnings == []
    file.unlink()
    restore_backup(saved.path, paths)
    assert file.read_bytes() == b"dinh kem"


def test_backup_works_before_notices_table_exists(paths):
    with session(paths) as db:
        Notice.metadata.tables["notice_recipients"].drop(db.get_bind())
        Notice.metadata.tables["notices"].drop(db.get_bind())
    saved = create_backup(paths)
    restore_backup(saved.path, paths)
    assert titles(paths) == {"Giáo trình"}


def test_restore_brings_back_exactly_the_old_state(paths):
    saved = create_backup(paths)
    assert (saved.counts["documents"], saved.warnings) == (1, [])
    delete_document(paths, "Giáo trình", "a")
    add_document(paths, "Slide mới", "b", b"noi dung B")

    _, previous = restore_backup(saved.path, paths)
    assert titles(paths) == {"Giáo trình"}
    assert files(paths) == {file_name("a")}  # tệp của tài liệu mới đã được dọn
    assert (paths.files / file_name("a")).read_bytes() == b"noi dung A"

    restore_backup(previous, paths)  # quay lại trạng thái trước khi phục hồi
    assert titles(paths) == {"Slide mới"}
    assert files(paths) == {file_name("b")}


def test_restore_clears_index_built_from_other_data(paths):
    """Chỉ mục nhận ra tài liệu bằng số hiệu phiên bản nên không được giữ lại qua lần phục hồi."""
    saved = create_backup(paths)
    paths.index.mkdir(exist_ok=True)
    for name in ("bm25.json", "vectors.npz"):
        (paths.index / name).write_text("cu")
    restore_backup(saved.path, paths)
    assert not (paths.index / "bm25.json").exists() and not (paths.index / "vectors.npz").exists()


def test_backups_in_the_same_second_do_not_collide(paths):
    assert len({create_backup(paths).path for _ in range(3)}) == 3


def test_office_preview_is_backed_up_with_its_document(paths):
    name = f"cc/{'c' * 32}.docx"
    add_document(paths, "Bài Word", "c", b"noi dung")
    (paths.files / file_name("c")).rename(paths.files / name)
    (paths.files / f"{name}.pdf").write_bytes(b"ban xem truoc")
    with session(paths) as db:
        db.get(DocumentVersion, 2).file_path = name
        db.commit()
    backup = create_backup(paths)
    (paths.files / f"{name}.pdf").unlink()
    restore_backup(backup.path, paths)
    assert (paths.files / f"{name}.pdf").read_bytes() == b"ban xem truoc"


def test_restore_to_a_new_machine(paths, tmp_path):
    saved = create_backup(paths)
    new = tmp_path / "may-moi"
    new = DataPaths(new / "app.db", new / "files", new / "index", new / "backups")
    assert restore_backup(saved.path, new)[1] is None
    assert (titles(new), files(new)) == ({"Giáo trình"}, {file_name("a")})


def test_restore_over_broken_database_keeps_it_aside(paths):
    saved = create_backup(paths)
    paths.database.write_bytes(b"hong" * 1000)
    (paths.database.parent / "app.db-journal").write_bytes(b"nhat ky cu")
    _, previous = restore_backup(saved.path, paths)
    assert titles(paths) == {"Giáo trình"}
    assert previous.read_bytes() == b"hong" * 1000
    assert not (paths.database.parent / "app.db-journal").exists()


def test_backup_while_server_is_writing(paths):
    """Máy chủ đang giữ khoá và đang ghi dở: bản sao lưu chỉ chứa những gì đã ghi xong."""
    writer = sqlite3.connect(paths.database, isolation_level=None)
    try:
        writer.execute("BEGIN IMMEDIATE")
        writer.execute("DELETE FROM documents WHERE 0")
        writer.execute("UPDATE users SET full_name = 'đang sửa dở'")
        with instance_lock(paths.index):
            saved = create_backup(paths)
        writer.execute("ROLLBACK")
    finally:
        writer.close()
    assert check_backup(saved.path).counts["users"] == 1


# ---------- Tệp học liệu có vấn đề ----------


def test_missing_or_changed_files_are_reported(paths):
    add_document(paths, "Slide", "b", b"B")
    (paths.files / file_name("a")).unlink()
    (paths.files / file_name("b")).write_bytes(b"da bi sua")
    saved = create_backup(paths)
    assert len(saved.warnings) == 2
    assert file_name("a") in saved.warnings[0] and file_name("b") in saved.warnings[1]
    assert check_backup(saved.path).warnings == saved.warnings


# ---------- Bản sao lưu hỏng ----------


def broken_file(entries):
    entries[f"files/{file_name('a')}"] = b"bi sua"


def missing_file(entries):
    del entries[f"files/{file_name('a')}"]


def extra_file(entries):
    entries["la.txt"] = b"x"


def escaping_name(entries):
    manifest = json.loads(entries["manifest.json"])
    entries["files/../../thoat.pdf"] = b"x"
    manifest["hashes"]["files/../../thoat.pdf"] = hashlib.sha256(b"x").hexdigest()
    entries["manifest.json"] = json.dumps(manifest).encode()


def other_format(entries):
    entries["manifest.json"] = json.dumps(json.loads(entries["manifest.json"]) | {"format": 99}).encode()


def no_manifest(entries):
    del entries["manifest.json"]


@pytest.mark.parametrize(
    "change", [broken_file, missing_file, extra_file, escaping_name, other_format, no_manifest]
)
def test_bad_backup_is_refused_and_nothing_changes(paths, change):
    saved = create_backup(paths)
    rewrite(saved.path, change)
    add_document(paths, "Slide mới", "b", b"B")
    before = paths.database.read_bytes()
    with pytest.raises(BackupError):
        restore_backup(saved.path, paths)
    assert paths.database.read_bytes() == before
    assert files(paths) == {file_name("a"), file_name("b")}
    assert not list(paths.backups.parent.rglob("thoat.pdf"))


def test_truncated_or_foreign_file_is_refused(paths, tmp_path):
    saved = create_backup(paths)
    data = saved.path.read_bytes()
    for content in (data[: len(data) // 2], b"khong phai zip", b""):
        saved.path.write_bytes(content)
        with pytest.raises(BackupError):
            check_backup(saved.path)
    with pytest.raises(BackupError, match="Không tìm thấy"):
        check_backup(tmp_path / "khong-co.zip")


def test_backup_from_older_schema_is_refused(paths):
    with sqlite3.connect(paths.database) as db:
        db.execute("ALTER TABLE qa_logs DROP COLUMN latency_ms")
    db.close()
    with pytest.raises(BackupError, match="latency_ms"):
        create_backup(paths)
    assert not list(paths.backups.iterdir())  # không để lại bản dở dang


# ---------- Khoá và cấu hình ----------


def test_restore_refused_while_server_runs(paths, monkeypatch):
    saved = create_backup(paths)
    monkeypatch.setattr(module, "instance_lock", lambda directory: instance_lock(directory, wait_seconds=0))
    with instance_lock(paths.index), pytest.raises(BackupError, match="tắt máy chủ"):
        restore_backup(saved.path, paths)
    restore_backup(saved.path, paths)  # khoá đã nhả


def test_only_one_instance(tmp_path):
    with instance_lock(tmp_path), pytest.raises(AlreadyRunning), instance_lock(tmp_path, wait_seconds=0):
        pass


@pytest.mark.parametrize("url", ["postgresql://u:p@h/db", "sqlite://", "sqlite:///:memory:"])
def test_other_databases_are_refused(monkeypatch, url):
    monkeypatch.setattr(module, "settings", replace(module.settings, database_url=url))
    with pytest.raises(BackupError, match="pg_dump"):
        DataPaths.from_settings()
