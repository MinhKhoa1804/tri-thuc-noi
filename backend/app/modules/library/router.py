"""API học phần, tài liệu, phiên bản và cấp quyền. Người trình bày: Khoa."""

from __future__ import annotations

import re
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.contracts import Role
from app.core.db import get_db
from app.modules.analytics.service import log_access
from app.modules.auth.deps import CurrentUser, require_role
from app.modules.auth.models import ClassGroup
from app.modules.ingest import jobs
from app.modules.library import service, storage
from app.modules.library.models import Document
from app.modules.library.schemas import (
    AccessRule,
    ClassOut,
    CourseIn,
    CourseOut,
    DocumentDetail,
    DocumentOut,
    DocumentPatch,
    Kind,
    SameFile,
    ShortText,
)

router = APIRouter(tags=["library"])

Db = Annotated[Session, Depends(get_db)]
admin_only = [Depends(require_role(Role.ADMIN))]
staff_only = [Depends(require_role(Role.LECTURER))]


# ---------- Học phần, lớp ----------


@router.get("/courses", response_model=list[CourseOut])
def list_courses(db: Db, _: CurrentUser):
    """Danh sách học phần kèm chương."""
    return service.list_courses(db)


@router.post("/courses", response_model=CourseOut, status_code=201, dependencies=admin_only)
def create_course(body: CourseIn, db: Db):
    return service.save_course(db, body)


@router.put("/courses/{course_id}", response_model=CourseOut, dependencies=admin_only)
def update_course(course_id: int, body: CourseIn, db: Db):
    """Gửi đầy đủ danh sách chương; chương cũ không có trong danh sách sẽ bị xoá."""
    return service.save_course(db, body, course_id)


@router.delete("/courses/{course_id}", status_code=204, dependencies=admin_only)
def delete_course(course_id: int, db: Db) -> None:
    service.delete_course(db, course_id)


@router.get("/classes", response_model=list[ClassOut], dependencies=staff_only)
def list_classes(db: Db):
    """Danh sách lớp, để giảng viên chọn khi cấp quyền."""
    return db.scalars(select(ClassGroup).order_by(ClassGroup.code)).all()


# ---------- Tài liệu ----------


@router.get("/documents", response_model=list[DocumentOut])
def list_documents(
    db: Db,
    user: CurrentUser,
    course_id: int | None = None,
    chapter_id: int | None = None,
    q: str | None = None,
):
    """Chỉ trả tài liệu người dùng hiện tại được xem."""
    return service.list_documents(db, user, course_id, chapter_id, q)


@router.post("/documents", response_model=DocumentDetail, status_code=201, dependencies=staff_only)
def create_document(
    db: Db,
    user: CurrentUser,
    course_id: Annotated[int, Form()],
    title: Annotated[ShortText, Form()],
    author: Annotated[ShortText, Form()],
    kind: Annotated[Kind, Form()],
    license_note: Annotated[ShortText, Form()],
    file: Annotated[UploadFile, File()],
    chapter_id: Annotated[int | None, Form()] = None,
):
    """Tạo tài liệu kèm phiên bản 1. Lúc mới tạo chỉ người tải lên và quản trị viên thấy."""
    service.check_placement(db, course_id, chapter_id)
    document = Document(
        course_id=course_id,
        chapter_id=chapter_id,
        title=title,
        author=author,
        kind=kind,
        license_note=license_note,
        created_by=user.id,
    )
    service.add_version(db, user, document, file.file, file.filename)
    jobs.enqueue(document.current_version_id)
    return service.detail(db, user, document)


# Phải đứng trước /documents/{document_id}, nếu không "same-file" bị hiểu là mã tài liệu
@router.get("/documents/same-file", response_model=list[SameFile], dependencies=staff_only)
def same_file(db: Db, user: CurrentUser, sha256: Annotated[str, Query(pattern="^[0-9a-f]{64}$")]):
    """Tài liệu đã chứa đúng tệp này, để cảnh báo trước khi tải lên. Chỉ nêu tài liệu người gọi được xem."""
    return service.documents_with_file(db, user, sha256)


@router.get("/documents/{document_id}", response_model=DocumentDetail)
def get_document(document_id: int, db: Db, user: CurrentUser):
    document = service.get_visible(db, user, document_id)
    log_access(db, user, "view", document_id)
    return service.detail(db, user, document)


@router.patch("/documents/{document_id}", response_model=DocumentDetail)
def update_document(document_id: int, body: DocumentPatch, db: Db, user: CurrentUser):
    document = service.get_managed(db, user, document_id)
    service.update_document(db, document, body.model_dump(exclude_unset=True))
    return service.detail(db, user, document)


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: int, db: Db, user: CurrentUser) -> None:
    service.delete_document(db, service.get_managed(db, user, document_id))
    jobs.refresh_index()


@router.post("/documents/{document_id}/versions", response_model=DocumentDetail, status_code=201)
def upload_new_version(
    document_id: int, db: Db, user: CurrentUser, file: Annotated[UploadFile, File()]
):
    document = service.get_managed(db, user, document_id)
    service.add_version(db, user, document, file.file, file.filename)
    jobs.enqueue(document.current_version_id)
    return service.detail(db, user, document)


@router.get("/documents/{document_id}/download", response_class=FileResponse)
def download(document_id: int, db: Db, user: CurrentUser, version_no: int | None = None):
    document = service.get_visible(db, user, document_id)
    version = service.version_for_download(db, user, document, version_no)
    path = storage.full_path(version.file_path)
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tệp không còn trên máy chủ")
    log_access(db, user, "download", document_id)
    # Bỏ các ký tự Windows không cho phép trong tên tệp
    safe_title = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", document.title)
    return FileResponse(path, filename=f"{safe_title}_v{version.version_no}.{version.file_type}")


@router.put("/documents/{document_id}/access", status_code=204)
def set_access(document_id: int, rules: list[AccessRule], db: Db, user: CurrentUser) -> None:
    service.set_access(db, service.get_managed(db, user, document_id), rules)
