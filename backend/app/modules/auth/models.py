"""Bảng người dùng và lớp. Phụ trách: Nguyễn Lê Minh Khoa."""

from __future__ import annotations

from sqlalchemy import Column, ForeignKey, Integer, String, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.contracts import Role
from app.core.db import Base

class_members = Table(
    "class_members",
    Base.metadata,
    Column("class_id", ForeignKey("class_groups.id", ondelete="CASCADE"), primary_key=True),
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(128))
    role: Mapped[str] = mapped_column(String(16))  # giá trị của contracts.Role

    classes: Mapped[list["ClassGroup"]] = relationship(secondary=class_members, back_populates="members")

    @property
    def is_admin(self) -> bool:
        """Quản trị viên tối cao hoặc đồng quản trị viên. Hai vai trò chỉ khác nhau ở `auth/admin.py`."""
        return self.role in (Role.ADMIN.value, Role.CO_ADMIN.value)


class ClassGroup(Base):
    """Lớp học (vd. 'KTLT-K45-01')."""

    __tablename__ = "class_groups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(128))

    members: Mapped[list[User]] = relationship(secondary=class_members, back_populates="classes")


class UserProfile(Base):
    """Thông tin phụ do chính người dùng điền. Bảng riêng nên CSDL đang dùng không phải thêm cột."""

    __tablename__ = "user_profiles"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    email: Mapped[str] = mapped_column(String(254), default="")
    phone: Mapped[str] = mapped_column(String(20), default="")
    bio: Mapped[str] = mapped_column(String(300), default="")
