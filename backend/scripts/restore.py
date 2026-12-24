"""Phục hồi dữ liệu từ một bản sao lưu. Phải tắt máy chủ trước.

Cách dùng, trong thư mục backend:
    .venv\\Scripts\\python.exe scripts\\restore.py data\\backups\\sao-luu-....zip
    .venv\\Scripts\\python.exe scripts\\restore.py --check data\\backups\\sao-luu-....zip   (chỉ kiểm tra)
"""

import argparse
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.backup import BackupError, DataPaths, check_backup, restore_backup


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Phục hồi dữ liệu Tri Thức Nội")
    parser.add_argument("archive", type=Path, help="tệp .zip do scripts/backup.py tạo ra")
    parser.add_argument("--check", action="store_true", help="chỉ kiểm tra, không thay đổi gì")
    parser.add_argument("--yes", action="store_true", help="không hỏi lại")
    args = parser.parse_args()
    try:
        backup = check_backup(args.archive)
        print(f"Bản sao lưu nguyên vẹn, tạo lúc {backup.created_at}.")
        print("Gồm {users} người dùng, {documents} tài liệu, {qa_logs} câu hỏi.".format(**backup.counts))
        for warning in backup.warnings:
            print(f"CẢNH BÁO lúc sao lưu: {warning}")
        if args.check:
            return 0

        paths = DataPaths.from_settings()
        print(f"Dữ liệu hiện tại ở {paths.database} và {paths.files} sẽ được THAY bằng bản này.")
        if not args.yes and input('Gõ "co" rồi Enter để tiếp tục: ').strip().lower() not in ("co", "có"):
            print("Đã huỷ, không thay đổi gì.")
            return 1
        _, previous = restore_backup(args.archive, paths)
    except EOFError:
        print("Đã huỷ, không thay đổi gì.")
        return 1
    except (BackupError, OSError, sqlite3.Error) as exc:
        print(f"KHÔNG phục hồi được: {exc}")
        return 1
    print("Đã phục hồi. Hãy bật lại máy chủ; chỉ mục tìm kiếm và trợ lý sẽ tự dựng lại trong ít phút.")
    if previous is not None:
        print(f"Dữ liệu trước khi phục hồi được giữ ở {previous}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
