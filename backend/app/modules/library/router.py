"""Quản lý học phần, chương, tài liệu, phiên bản, phân quyền. Phụ trách: Khoa."""

from fastapi import APIRouter, File, Form, UploadFile

from app.core.errors import not_implemented

router = APIRouter(tags=["library"])


@router.get("/courses")
def list_courses():
    """Danh sách học phần kèm chương."""
    raise not_implemented("Khoa")


@router.post("/courses")
def create_course():
    raise not_implemented("Khoa")


@router.get("/documents")
def list_documents(course_id: int | None = None, chapter_id: int | None = None, q: str | None = None):
    """Chỉ trả tài liệu người dùng hiện tại được xem."""
    raise not_implemented("Khoa")


@router.post("/documents")
def create_document(
    course_id: int = Form(...),
    title: str = Form(...),
    author: str = Form(...),
    kind: str = Form(...),
    license_note: str = Form(...),
    chapter_id: int | None = Form(None),
    file: UploadFile = File(...),
):
    """Tạo tài liệu + phiên bản 1, lưu tệp rồi giao cho ingest xử lý nền."""
    raise not_implemented("Khoa")


@router.get("/documents/{document_id}")
def get_document(document_id: int):
    raise not_implemented("Khoa")


@router.post("/documents/{document_id}/versions")
def upload_new_version(document_id: int, file: UploadFile = File(...)):
    raise not_implemented("Khoa")


@router.get("/documents/{document_id}/download")
def download(document_id: int, version_no: int | None = None):
    raise not_implemented("Khoa")


@router.put("/documents/{document_id}/access")
def set_access(document_id: int):
    raise not_implemented("Khoa")
