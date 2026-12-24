"""Bảng người dùng và lớp. Phụ trách: Nguyễn Lê Minh Khoa."""

from __future__ import annotations

from sqlalchemy import Column, ForeignKey, Integer, String, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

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


class ClassGroup(Base):
    """Lớp học (vd. 'KTLT-K45-01')."""

    __tablename__ = "class_groups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(128))

    members: Mapped[list[User]] = relationship(secondary=class_members, back_populates="classes")
