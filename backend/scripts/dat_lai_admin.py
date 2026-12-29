"""Đặt lại mật khẩu cho quản trị viên tối cao khi quên. Không ai khác đặt lại được trên trang web.

Chỉ chạy được trên máy đặt máy chủ, trong thư mục backend/ (máy chủ đang chạy cũng được):
    .venv\\Scripts\\python.exe scripts\\dat_lai_admin.py

Mật khẩu mới gõ ngay trên cửa sổ lệnh và không hiện ra. Cố ý không nhận mật khẩu qua tham số, vì cửa sổ lệnh
lưu lại các lệnh đã gõ.
"""

from __future__ import annotations

import sys
from getpass import getpass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.contracts import Role
from app.core.db import SessionLocal
from app.core.security import hash_password
from app.modules.auth.models import User
from app.modules.auth.router import check_password
from scripts.mat_khau_mau import SAMPLES


def reset_admin(db: Session) -> str:
    """Hỏi mật khẩu mới và lưu. Trả tên đăng nhập; có gì không ổn thì ném ValueError và không đổi gì."""
    admins = list(db.scalars(select(User).where(User.role == Role.ADMIN.value)))
    if len(admins) != 1:
        raise ValueError(f"Có {len(admins)} quản trị viên tối cao, cần đúng một. Hãy bật máy chủ một lần rồi thử lại")
    admin = admins[0]
    print(f"Đặt lại mật khẩu cho {admin.username} ({admin.full_name}). Chữ gõ vào sẽ không hiện ra.")
    password = check_password(getpass("Mật khẩu mới (từ 8 ký tự): "))
    if password in SAMPLES:
        raise ValueError("Đây là mật khẩu mẫu, ai cũng biết. Hãy chọn mật khẩu khác")
    if getpass("Nhập lại: ") != password:
        raise ValueError("Hai lần nhập không giống nhau")
    admin.password_hash = hash_password(password)
    db.commit()
    return admin.username


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        with SessionLocal() as db:
            username = reset_admin(db)
    except ValueError as exc:
        print(f"Chưa đổi: {exc}.")
        return 1
    except OperationalError as exc:
        print(f"Chưa đổi: không đọc hoặc ghi được cơ sở dữ liệu ({exc.orig}).")
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nĐã dừng, chưa đổi gì.")
        return 1
    print(f"Đã đổi mật khẩu của {username}. Các máy đang đăng nhập tài khoản này phải đăng nhập lại.")
    print("Nếu trang đăng nhập báo sai quá nhiều lần, hãy chờ 15 phút hoặc bật lại máy chủ.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
