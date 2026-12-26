"""Sao lưu và phục hồi toàn bộ dữ liệu. Người trình bày: Khoa.

Giải thích chi tiết: docs/giai_thich/sao_luu.md

Một bản sao lưu là một tệp .zip gồm:
    app.db          bản chụp CSDL SQLite
    files/ab/...    tệp học liệu và tệp đính kèm thông báo mà CSDL đó nhắc tới, kèm bản PDF để xem của
                    DOCX và PPTX (nếu có)
    manifest.json   thời điểm sao lưu, mã băm SHA-256 của từng tệp ở trên
Không gồm chỉ mục tìm kiếm và kho vector (dựng lại được), mô hình AI (tải lại được), tệp .env (bí mật).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import BinaryIO

from sqlalchemy import make_url

from app.core.config import settings
from app.core.db import Base
from app.core.instance_lock import AlreadyRunning, instance_lock

FORMAT = 1
_DB, _MANIFEST = "app.db", "manifest.json"
_BLOCK = 1024 * 1024
# Đúng dạng tên mà library/storage.py sinh ra. Tên khác (ví dụ "files/../../x") thì từ chối cả bản sao lưu
_FILE_NAME = re.compile(r"files/[0-9a-f]{2}/[0-9a-f]{32}\.(pdf|docx|pptx|docx\.pdf|pptx\.pdf)")
_INDEX_FILES = ("bm25.json", "vectors.npz")


class BackupError(RuntimeError):
    """Không sao lưu hoặc phục hồi được; thông báo viết cho người dùng đọc."""


@dataclass(frozen=True)
class DataPaths:
    database: Path
    files: Path
    index: Path
    backups: Path

    @classmethod
    def from_settings(cls) -> DataPaths:
        url = make_url(settings.database_url)
        if url.get_backend_name() != "sqlite" or not url.database or url.database == ":memory:":
            raise BackupError("Lệnh này chỉ dùng cho CSDL SQLite. Với PostgreSQL hãy dùng pg_dump và pg_restore")
        return cls(Path(url.database), settings.storage_dir, settings.index_dir, settings.backup_dir)


@dataclass
class Backup:
    path: Path
    created_at: str
    counts: dict[str, int]  # số dòng của vài bảng chính, để người dùng nhận ra đúng bản cần tìm
    hashes: dict[str, str]  # tên trong tệp zip -> SHA-256
    warnings: list[str] = field(default_factory=list)


def _copy_with_hash(source: BinaryIO, target: BinaryIO) -> str:
    digest = hashlib.sha256()
    while block := source.read(_BLOCK):
        digest.update(block)
        target.write(block)
    return digest.hexdigest()


def _free_name(folder: Path, stem: str, suffix: str) -> Path:
    """Tên chưa ai dùng: hai lần sao lưu trong cùng một giây thì lần sau thêm "-2", "-3"..."""
    path, number = folder / f"{stem}{suffix}", 2
    while path.exists():
        path, number = folder / f"{stem}-{number}{suffix}", number + 1
    return path


# ---------- Sao lưu ----------


def _snapshot(database: Path, target: Path) -> tuple[dict[str, str], dict[str, int]]:
    """Chụp CSDL ra `target`. Trả về {đường dẫn tệp đã tải lên: mã băm lúc tải lên} và số dòng các bảng chính.

    Dùng API sao lưu của SQLite chứ không chép tệp: chép tệp lúc máy chủ đang ghi có thể được một
    bản nửa cũ nửa mới.
    """
    with closing(sqlite3.connect(database)) as source, closing(sqlite3.connect(target)) as copy:
        source.backup(copy)
        files = dict(copy.execute("SELECT file_path, sha256 FROM document_versions"))
        # CSDL phục hồi từ bản cũ chưa có bảng này cho tới khi máy chủ khởi động
        if copy.execute("SELECT 1 FROM sqlite_master WHERE name = 'notices'").fetchone():
            files |= dict(copy.execute("SELECT file_path, file_sha256 FROM notices WHERE file_path IS NOT NULL"))
        counts = {
            table: copy.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            for table in ("users", "documents", "qa_logs")
        }
    return files, counts


def create_backup(paths: DataPaths, prefix: str = "sao-luu") -> Backup:
    """Tạo một bản sao lưu, đọc lại để kiểm tra, rồi mới đặt tên chính thức. Máy chủ vẫn chạy được."""
    if not paths.database.is_file():
        raise BackupError(f"Chưa có CSDL ở {paths.database}")
    paths.backups.mkdir(parents=True, exist_ok=True)
    now = datetime.now().astimezone()
    target = _free_name(paths.backups, f"{prefix}-{now:%Y%m%d-%H%M%S}", ".zip")

    with tempfile.TemporaryDirectory(dir=paths.backups, prefix=".dang-tao-") as folder:
        snapshot, archive = Path(folder) / _DB, Path(folder) / "backup.zip"
        # Chụp CSDL TRƯỚC, chép tệp SAU: tệp tải lên sau lúc chụp chỉ thừa ra, không bị thiếu.
        # Còn nếu có tài liệu vừa bị xoá sau lúc chụp thì chụp lại một lần.
        for _ in range(2):
            snapshot.unlink(missing_ok=True)
            files, counts = _snapshot(paths.database, snapshot)
            if all((paths.files / name).is_file() for name in files):
                break

        backup = Backup(target, now.isoformat(timespec="seconds"), counts, {})
        with zipfile.ZipFile(archive, "w") as output:
            _add(output, backup, _DB, snapshot, zipfile.ZIP_DEFLATED)
            for name, uploaded_hash in sorted(files.items()):
                if not (paths.files / name).is_file():
                    backup.warnings.append(f"Thiếu tệp {name}")
                    continue
                # PDF, DOCX, PPTX đã nén sẵn, nén nữa chỉ tốn thời gian
                _add(output, backup, f"files/{name}", paths.files / name, zipfile.ZIP_STORED)
                if backup.hashes[f"files/{name}"] != uploaded_hash:
                    backup.warnings.append(f"Tệp {name} đã khác lúc tải lên, có thể bị hỏng")
                # Kèm bản xem trước, để máy phục hồi không có Word vẫn hiện được trang gốc
                if not name.endswith(".pdf") and (paths.files / f"{name}.pdf").is_file():
                    _add(output, backup, f"files/{name}.pdf", paths.files / f"{name}.pdf", zipfile.ZIP_STORED)
            manifest = {"format": FORMAT} | {
                name: getattr(backup, name) for name in ("created_at", "counts", "hashes", "warnings")
            }
            output.writestr(_MANIFEST, json.dumps(manifest, ensure_ascii=False, indent=1))
        check_backup(archive)
        os.replace(archive, target)
    return backup


def _add(output: zipfile.ZipFile, backup: Backup, name: str, path: Path, compression: int) -> None:
    info = zipfile.ZipInfo.from_file(path, name)
    info.compress_type = compression
    with path.open("rb") as source, output.open(info, "w") as target:
        backup.hashes[name] = _copy_with_hash(source, target)


# ---------- Kiểm tra ----------


def check_backup(archive: Path) -> Backup:
    """Giải nén ra thư mục tạm và kiểm tra mọi thứ. Ném BackupError nếu bản sao lưu không dùng được."""
    with tempfile.TemporaryDirectory(prefix="ttn-kiem-tra-") as folder:
        return _extract(archive, Path(folder))


def _extract(archive: Path, folder: Path) -> Backup:
    """Giải nén vào `folder`, vừa ghi vừa so mã băm từng tệp với manifest."""
    if not archive.is_file():
        raise BackupError(f"Không tìm thấy {archive}")
    try:
        with zipfile.ZipFile(archive) as source:
            manifest = json.loads(source.read(_MANIFEST))
            if manifest["format"] != FORMAT:
                raise BackupError("Bản sao lưu được tạo bởi phiên bản phần mềm khác, không đọc được")
            hashes = manifest["hashes"]
            names = source.namelist()
            if sorted(names) != sorted([*hashes, _MANIFEST]) or _DB not in hashes:
                raise BackupError("Bản sao lưu thiếu hoặc thừa tệp so với danh sách bên trong")
            for name, expected in hashes.items():
                if name != _DB and not _FILE_NAME.fullmatch(name):
                    raise BackupError(f"Bản sao lưu chứa tên tệp lạ: {name}")
                target = folder / name
                target.parent.mkdir(parents=True, exist_ok=True)
                with source.open(name) as packed, target.open("wb") as out:
                    if _copy_with_hash(packed, out) != expected:
                        raise BackupError(f"Bản sao lưu bị hỏng ở tệp {name}")
            backup = Backup(archive, manifest["created_at"], manifest["counts"], hashes, manifest["warnings"])
    except (zipfile.BadZipFile, EOFError, KeyError, TypeError, ValueError, NotImplementedError) as exc:
        raise BackupError(f"{archive.name} không phải bản sao lưu hợp lệ, hoặc đã bị hỏng") from exc
    _check_database(folder / _DB)
    return backup


def _check_database(path: Path) -> None:
    """CSDL phải nguyên vẹn và có đủ các cột mà phần mềm hiện tại cần (bảng thiếu thì máy chủ tự tạo)."""
    import app.core.init_db  # noqa: F401  (nạp mọi models để Base biết đủ các bảng)

    try:
        with closing(sqlite3.connect(path)) as db:
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise BackupError("CSDL trong bản sao lưu bị hỏng")
            for table in Base.metadata.sorted_tables:
                existing = {row[1] for row in db.execute(f"PRAGMA table_info({table.name})")}
                missing = {column.name for column in table.columns} - existing
                if existing and missing:
                    raise BackupError(
                        f"Bản sao lưu từ phiên bản cũ: bảng {table.name} thiếu cột {', '.join(sorted(missing))}"
                    )
    except sqlite3.DatabaseError as exc:
        raise BackupError("CSDL trong bản sao lưu bị hỏng") from exc


# ---------- Phục hồi ----------


def restore_backup(archive: Path, paths: DataPaths) -> tuple[Backup, Path | None]:
    """Thay dữ liệu hiện tại bằng bản sao lưu. Trả về bản đã phục hồi và nơi giữ dữ liệu trước đó.

    Thứ tự các bước bảo đảm: mất điện ở bước nào thì cũng còn nguyên dữ liệu cũ hoặc đã có đủ dữ liệu mới.
    Bước quyết định là bước 5, thay tệp CSDL bằng một thao tác đổi tên duy nhất.
    """
    try:
        with instance_lock(paths.index):
            return _restore(archive, paths)
    except AlreadyRunning as exc:
        raise BackupError("Máy chủ đang chạy. Hãy tắt máy chủ (Ctrl+C) rồi phục hồi lại") from exc


def _restore(archive: Path, paths: DataPaths) -> tuple[Backup, Path | None]:
    paths.backups.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=paths.backups, prefix=".dang-phuc-hoi-") as folder:
        # 1. Kiểm tra bản sao lưu trước khi đụng vào bất cứ thứ gì
        staged = Path(folder)
        backup = _extract(archive, staged)

        # 2. Giữ lại dữ liệu hiện tại
        previous, old_files = _keep_current(paths)

        # 3. Thêm tệp học liệu. Tên tệp là ngẫu nhiên nên không đè lên tệp của dữ liệu hiện tại
        new_files = {name.removeprefix("files/") for name in backup.hashes if name != _DB}
        for name in new_files:
            _put(staged / "files" / name, paths.files / name)

        # 4. Xoá chỉ mục TRƯỚC khi thay CSDL. Chỉ mục nhận ra tài liệu bằng số hiệu phiên bản, mà cùng
        # một số hiệu ở hai CSDL có thể là hai tài liệu khác nhau; giữ lại thì sẽ trích nhầm nội dung.
        # Máy chủ dựng lại chỉ mục khi khởi động.
        for name in _INDEX_FILES:
            (paths.index / name).unlink(missing_ok=True)

        # 5. Thay CSDL
        try:
            _put(staged / _DB, paths.database)
        except PermissionError as exc:
            raise BackupError("Có chương trình khác đang mở CSDL. Hãy tắt chương trình đó rồi thử lại") from exc

    # 6. Dọn những tệp học liệu chỉ thuộc dữ liệu trước đó; chúng đã nằm trong bản sao lưu ở bước 2
    for name in old_files - new_files:
        (paths.files / name).unlink(missing_ok=True)
    return backup, previous


def _keep_current(paths: DataPaths) -> tuple[Path | None, set[str]]:
    """Sao lưu dữ liệu hiện tại. Trả về nơi giữ và các tệp học liệu đã có trong đó."""
    if not paths.database.is_file():
        return None, set()
    try:
        current = create_backup(paths, prefix="truoc-phuc-hoi")
        return current.path, {name.removeprefix("files/") for name in current.hashes if name != _DB}
    except (sqlite3.DatabaseError, BackupError):
        # CSDL hiện tại đã hỏng, có khi chính vì vậy mới cần phục hồi: cất riêng nguyên trạng, không
        # xoá tệp nào. Tệp "-journal" cũng phải dời đi, nếu không SQLite sẽ áp nó vào CSDL mới.
        aside = _free_name(paths.backups, f"csdl-hong-{datetime.now():%Y%m%d-%H%M%S}", ".db")
        shutil.copy2(paths.database, aside)
        for suffix in ("-journal", "-wal", "-shm"):
            extra = Path(f"{paths.database}{suffix}")
            if extra.exists():
                shutil.move(extra, f"{aside}{suffix}")
        return aside, set()


def _put(source: Path, target: Path) -> None:
    """Chép qua tệp tạm rồi đổi tên, để `target` không bao giờ ở trạng thái chép dở."""
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    try:
        shutil.copyfile(source, temporary)
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
