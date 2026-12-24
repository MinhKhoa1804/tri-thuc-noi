"""Tập lệnh khởi tạo dữ liệu giả lập cho môi trường phát triển (AG-05).

Cách chạy (trong thư mục backend):
    .venv\\Scripts\\python.exe scripts\\seed.py

Tất cả tài khoản, tên người, lớp học và học phần đều là dữ liệu giả lập.
Có thể chạy lặp lại nhiều lần mà không bị nhân đôi bản ghi.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Đảm bảo import được gói `app` khi chạy trực tiếp `python scripts/seed.py`.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.contracts import Role
from app.core.db import SessionLocal, engine
from app.core.init_db import create_tables
from app.core.security import hash_password
from app.modules.auth.models import ClassGroup, User
from app.modules.library.models import Chapter, Course

# Mật khẩu giả lập dùng chung cho môi trường dev (xem backend/data/seed/README.md).
ADMIN_PASSWORD = "Admin@123"
LECTURER_PASSWORD = "Gv@123"
STUDENT_PASSWORD = "Hv@123"

SEED_CLASSES = [
    ("KTLT-01", "Lớp Kỹ thuật lập trình 01"),
    ("CTDL-01", "Lớp Cấu trúc dữ liệu 01"),
    ("CSDL-01", "Lớp Cơ sở dữ liệu 01"),
]

SEED_COURSES = [
    (
        "KTLT",
        "Kỹ thuật lập trình",
        [
            (1, "Chương 1. Tổng quan về lập trình"),
            (2, "Chương 2. Hàm và đệ quy"),
            (3, "Chương 3. Con trỏ và mảng động"),
            (4, "Chương 4. Thuật toán sắp xếp và tìm kiếm"),
        ],
    ),
    (
        "CTDL",
        "Cấu trúc dữ liệu và giải thuật",
        [
            (1, "Chương 1. Đánh giá độ phức tạp"),
            (2, "Chương 2. Danh sách liên kết, ngăn xếp, hàng đợi"),
            (3, "Chương 3. Cây và đồ thị cơ bản"),
        ],
    ),
    (
        "CSDL",
        "Cơ sở dữ liệu",
        [
            (1, "Chương 1. Mô hình thực thể - liên kết"),
            (2, "Chương 2. Đại số quan hệ và SQL"),
            (3, "Chương 3. Chuẩn hóa dữ liệu"),
        ],
    ),
]

SEED_USERS = [
    # 1 quản trị viên
    ("admin", "Quản trị viên Mẫu", Role.ADMIN.value, ADMIN_PASSWORD, ["KTLT-01", "CTDL-01", "CSDL-01"]),
    # 3 giảng viên
    ("gv01", "Giảng viên Mẫu 01", Role.LECTURER.value, LECTURER_PASSWORD, ["KTLT-01"]),
    ("gv02", "Giảng viên Mẫu 02", Role.LECTURER.value, LECTURER_PASSWORD, ["CTDL-01"]),
    ("gv03", "Giảng viên Mẫu 03", Role.LECTURER.value, LECTURER_PASSWORD, ["CSDL-01"]),
    # 20 học viên phân bổ vào 3 lớp (7 + 7 + 6)
    *[
        (
            f"hv{i:02d}",
            f"Học viên Mẫu {i:02d}",
            Role.STUDENT.value,
            STUDENT_PASSWORD,
            ["KTLT-01" if i <= 7 else ("CTDL-01" if i <= 14 else "CSDL-01")],
        )
        for i in range(1, 21)
    ],
]


def _seed_classes(db: Session) -> dict[str, ClassGroup]:
    """Chèn 3 lớp học giả lập nếu chưa tồn tại và trả về ánh xạ code -> ClassGroup."""
    class_map: dict[str, ClassGroup] = {}
    for code, name in SEED_CLASSES:
        cls = db.scalar(select(ClassGroup).where(ClassGroup.code == code))
        if cls is None:
            cls = ClassGroup(code=code, name=name)
            db.add(cls)
            db.flush()
        class_map[code] = cls
    return class_map


def _seed_users(db: Session, class_map: dict[str, ClassGroup]) -> None:
    """Chèn 1 admin, 3 giảng viên, 20 học viên giả lập và gắn lớp không trùng lặp."""
    for username, full_name, role, raw_password, class_codes in SEED_USERS:
        user = db.scalar(select(User).where(User.username == username))
        if user is None:
            user = User(
                username=username,
                password_hash=hash_password(raw_password),
                full_name=full_name,
                role=role,
            )
            db.add(user)
            db.flush()

        existing_class_ids = {cls.id for cls in user.classes}
        for code in class_codes:
            cls = class_map[code]
            if cls.id not in existing_class_ids:
                user.classes.append(cls)
                existing_class_ids.add(cls.id)


def _seed_courses_and_chapters(db: Session) -> None:
    """Chèn 3 học phần kèm chương tương ứng, kiểm tra theo mã học phần và thứ tự chương."""
    for code, name, chapters in SEED_COURSES:
        course = db.scalar(select(Course).where(Course.code == code))
        if course is None:
            course = Course(code=code, name=name)
            db.add(course)
            db.flush()

        existing_orders = set(
            db.scalars(select(Chapter.order).where(Chapter.course_id == course.id)).all()
        )
        for order, title in chapters:
            if order not in existing_orders:
                db.add(Chapter(course_id=course.id, order=order, title=title))
                existing_orders.add(order)


def seed() -> dict[str, int]:
    """Tạo bảng (nếu thiếu), chèn dữ liệu giả lập idempotent và trả về số lượng bản ghi."""
    create_tables(engine)
    with SessionLocal() as db:
        class_map = _seed_classes(db)
        _seed_users(db, class_map)
        _seed_courses_and_chapters(db)
        db.commit()

        counts = {
            "users": db.scalar(select(func.count(User.id))) or 0,
            "class_groups": db.scalar(select(func.count(ClassGroup.id))) or 0,
            "courses": db.scalar(select(func.count(Course.id))) or 0,
            "chapters": db.scalar(select(func.count(Chapter.id))) or 0,
        }
    return counts


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows mặc định không ghi được chữ Việt ra tệp
    totals = seed()
    print(
        "Đã khởi tạo dữ liệu giả lập: "
        f"{totals['users']} người dùng, "
        f"{totals['class_groups']} lớp học, "
        f"{totals['courses']} học phần, "
        f"{totals['chapters']} chương."
    )
