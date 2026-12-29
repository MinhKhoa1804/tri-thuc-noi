"""Hình dạng dữ liệu vào/ra của API học liệu, khớp docs/API_CONTRACT.md."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, PlainSerializer, StringConstraints

Kind = Literal["giao_trinh", "bai_giang", "slide", "de_cuong"]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
Code = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)]


def _utc_iso(value: datetime) -> str:
    """CSDL lưu giờ UTC không kèm múi giờ; thêm "Z" để trình duyệt đổi đúng sang giờ Việt Nam."""
    return value.replace(tzinfo=UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


UtcTime = Annotated[datetime, PlainSerializer(_utc_iso, return_type=str)]


class _FromDb(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Học phần ----------


class ChapterIn(BaseModel):
    id: int | None = None  # có id: sửa chương cũ; không có: thêm chương mới
    order: int
    title: ShortText


class CourseIn(BaseModel):
    code: Code
    name: ShortText
    chapters: list[ChapterIn] = []


class ChapterOut(_FromDb):
    id: int
    order: int
    title: str


class CourseOut(_FromDb):
    id: int
    code: str
    name: str
    chapters: list[ChapterOut]


class ClassOut(_FromDb):
    id: int
    code: str
    name: str


# ---------- Tài liệu ----------


class AccessRule(_FromDb):
    """Cấp quyền cho MỘT vai trò hoặc MỘT lớp."""

    role: Literal["lecturer", "student"] | None = None
    class_id: int | None = None
    can_view: bool = True
    can_download: bool = False


class VersionOut(_FromDb):
    id: int
    version_no: int
    file_type: str
    status: str
    uploaded_at: UtcTime


class DocumentPatch(BaseModel):
    """Chỉ những trường được gửi lên mới bị thay đổi."""

    course_id: int | None = None
    chapter_id: int | None = None
    title: ShortText | None = None
    author: ShortText | None = None
    kind: Kind | None = None
    license_note: ShortText | None = None


class SameFile(_FromDb):
    id: int
    title: str


class DocumentOut(BaseModel):
    id: int
    course_id: int
    chapter_id: int | None
    title: str
    author: str
    kind: str
    license_note: str
    current_version: VersionOut
    can_download: bool
    can_manage: bool


class DocumentDetail(DocumentOut):
    versions: list[VersionOut]
    access: list[AccessRule] | None  # chỉ người quản lý tài liệu mới thấy
