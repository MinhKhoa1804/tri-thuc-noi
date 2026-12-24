"""Sao lưu CSDL và học liệu thành một tệp .zip. Không cần tắt máy chủ.

Cách dùng, trong thư mục backend:
    .venv\\Scripts\\python.exe scripts\\backup.py
    .venv\\Scripts\\python.exe scripts\\backup.py --out E:\\sao_luu      (lưu ra ổ khác, nên dùng)
"""

import argparse
import sqlite3
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.backup import BackupError, DataPaths, create_backup


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # Windows mặc định không ghi được chữ Việt ra tệp
    parser = argparse.ArgumentParser(description="Sao lưu dữ liệu Tri Thức Nội")
    parser.add_argument("--out", type=Path, help="thư mục lưu, mặc định backend/data/backups")
    args = parser.parse_args()
    try:
        paths = DataPaths.from_settings()
        backup = create_backup(replace(paths, backups=args.out.resolve()) if args.out else paths)
    except (BackupError, OSError, sqlite3.Error) as exc:
        print(f"KHÔNG sao lưu được: {exc}")
        return 1
    print(f"Đã sao lưu và kiểm tra lại: {backup.path} ({backup.path.stat().st_size / 1e6:.1f} MB)")
    print("Gồm {users} người dùng, {documents} tài liệu, {qa_logs} câu hỏi.".format(**backup.counts))
    for warning in backup.warnings:
        print(f"CẢNH BÁO: {warning}")
    print("Tệp này chứa toàn bộ dữ liệu, chỉ gửi cho người được phép.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
