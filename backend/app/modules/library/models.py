"""Bảng học liệu: học phần, chương, tài liệu, phiên bản, quyền truy cập, văn bản trang.

Phụ trách: Nguyễn Lê Minh Khoa.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Course(Base):
    """Học phần."""

    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(255))

    chapters: Mapped[list["Chapter"]] = relationship(back_populates="course", order_by="Chapter.order")


class Chapter(Base):
    __tablename__ = "chapters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"))
    order: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(255))

    course: Mapped[Course] = relationship(back_populates="chapters")


class Document(Base):
    """Một học liệu (giáo trình, bài giảng, slide, đề cương)."""

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"))
    chapter_id: Mapped[int | None] = mapped_column(ForeignKey("chapters.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(255))
    author: Mapped[str] = mapped_column(String(255))
    kind: Mapped[str] = mapped_column(String(32))  # giao_trinh | bai_giang | slide | de_cuong
    license_note: Mapped[str] = mapped_column(String(255))  # căn cứ được phép sử dụng
    current_version_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    versions: Mapped[list["DocumentVersion"]] = relationship(
        back_populates="document", order_by="DocumentVersion.version_no.desc()"
    )
    access: Mapped[list["DocumentAccess"]] = relationship(order_by="DocumentAccess.id")


class DocumentVersion(Base):
    __tablename__ = "document_versions"
    __table_args__ = (UniqueConstraint("document_id", "version_no"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"))
    version_no: Mapped[int] = mapped_column(Integer)
    file_path: Mapped[str] = mapped_column(String(512))  # tương đối so với storage_dir
    file_type: Mapped[str] = mapped_column(String(8))  # pdf | docx | pptx
    sha256: Mapped[str] = mapped_column(String(64))
    # pending -> processing -> ready | failed
    status: Mapped[str] = mapped_column(String(16), default="pending")
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    document: Mapped[Document] = relationship(back_populates="versions")


class DocumentAccess(Base):
    """Quy tắc phân quyền: cho một vai trò HOẶC một lớp được xem/tải tài liệu."""

    __tablename__ = "document_access"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"))
    role: Mapped[str | None] = mapped_column(String(16), nullable=True)
    class_id: Mapped[int | None] = mapped_column(ForeignKey("class_groups.id"), nullable=True)
    can_view: Mapped[bool] = mapped_column(Boolean, default=True)
    can_download: Mapped[bool] = mapped_column(Boolean, default=False)


class PageText(Base):
    """Văn bản đã trích xuất của từng trang (kết quả mô-đun ingest)."""

    __tablename__ = "page_texts"
    __table_args__ = (UniqueConstraint("version_id", "page_no"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("document_versions.id", ondelete="CASCADE"))
    page_no: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    from_ocr: Mapped[bool] = mapped_column(Boolean, default=False)
