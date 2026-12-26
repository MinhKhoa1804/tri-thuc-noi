"""Tìm và đổi mật khẩu các tài khoản còn dùng mật khẩu mẫu. Mật khẩu mẫu ghi trong mã nguồn nên ai cũng biết.

Chạy trong thư mục backend/:
    .venv\\Scripts\\python.exe scripts\\mat_khau_mau.py           (chỉ xem; còn tài khoản mẫu thì mã thoát là 1)
    .venv\\Scripts\\python.exe scripts\\mat_khau_mau.py --doi     (đổi thành mật khẩu ngẫu nhiên, ghi ra một tệp)
"""

from __future__ import annotations

import argparse
import csv
import secrets
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import BASE_DIR
from app.core.db import SessionLocal
from app.core.security import hash_password, verify_password
from app.modules.auth.models import User
from scripts.seed import ADMIN_PASSWORD, LECTURER_PASSWORD, STUDENT_PASSWORD

SAMPLES = (STUDENT_PASSWORD, LECTURER_PASSWORD, ADMIN_PASSWORD)
LETTERS = "abcdefghjkmnpqrstuvwxyz23456789"  # bỏ các ký tự dễ nhìn nhầm: i, l, o, 0, 1


def find_sample_users(db: Session) -> list[User]:
    users = list(db.scalars(select(User).order_by(User.id)))
    # bcrypt cố ý chậm, nên kiểm tra nhiều tài khoản cùng lúc
    hashes = [user.password_hash for user in users]
    with ThreadPoolExecutor(max_workers=4) as pool:
        weak = list(pool.map(lambda h: any(verify_password(p, h) for p in SAMPLES), hashes))
    return [user for user, is_weak in zip(users, weak, strict=True) if is_weak]


def replace_passwords(db: Session, users: list[User], folder: Path) -> Path:
    """Ghi tệp trước rồi mới lưu CSDL: lỗi giữa chừng thì mật khẩu cũ vẫn dùng được."""
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"mat_khau_moi_{datetime.now():%Y%m%d_%H%M%S}.csv"
    with target.open("x", encoding="utf-8-sig", newline="") as file:  # utf-8-sig để Excel đọc đúng tiếng Việt
        writer = csv.writer(file)
        writer.writerow(["Tên đăng nhập", "Họ tên", "Mật khẩu mới"])
        for user in users:
            password = "".join(secrets.choice(LETTERS) for _ in range(12))
            writer.writerow([user.username, user.full_name, password])
            user.password_hash = hash_password(password)
    db.commit()
    return target


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Tìm và đổi mật khẩu mẫu")
    parser.add_argument("--doi", action="store_true", help="đổi thành mật khẩu ngẫu nhiên")
    parser.add_argument("--out", type=Path, default=BASE_DIR / "data", help="thư mục ghi tệp mật khẩu mới")
    args = parser.parse_args()
    with SessionLocal() as db:
        users = find_sample_users(db)
        if not users:
            print("Không còn tài khoản nào dùng mật khẩu mẫu.")
            return 0
        print(f"{len(users)} tài khoản dùng mật khẩu mẫu: {', '.join(user.username for user in users)}")
        if not args.doi:
            return 1
        target = replace_passwords(db, users, args.out)
    print(f"Đã đổi. Mật khẩu mới nằm trong tệp: {target}")
    print("Gửi riêng cho từng người, nhắc họ đổi lại, rồi xoá tệp này.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
