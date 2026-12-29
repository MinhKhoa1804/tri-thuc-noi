"""Quy tắc ai được xem, tải, quản lý tài liệu nào. Mọi nơi cần kiểm tra quyền đều gọi vào đây.

Người trình bày: Khoa.

| Vai trò    | Xem / tải                                         | Quản lý           |
|------------|---------------------------------------------------|-------------------|
| admin      | tất cả                                            | tất cả            |
| giảng viên | tài liệu mình tạo, cộng tài liệu được cấp quyền   | tài liệu mình tạo |
| học viên   | tài liệu được cấp quyền (theo vai trò hoặc lớp)   | không             |

Tài liệu mới chưa được cấp quyền cho ai: chỉ người tạo và admin thấy.
"""

from __future__ import annotations

from sqlalchemy import ColumnElement, Select, and_, exists, func, or_, select, true
from sqlalchemy.orm import Session

from app.contracts import Role
from app.core.security import LOCKED
from app.modules.auth.models import User, class_members
from app.modules.library.models import Document, DocumentAccess, DocumentVersion


def _granted(user: User, flag: ColumnElement[bool]) -> ColumnElement[bool]:
    """Điều kiện SQL trên bảng documents: người dùng có quyền `flag` hay không.

    `flag` là DocumentAccess.can_view hoặc DocumentAccess.can_download.
    Lọc ngay trong CSDL, nên tài liệu không được phép không bao giờ được đọc ra.
    """
    if user.is_admin:
        return true()
    class_ids = [c.id for c in user.classes]
    rule = exists().where(
        and_(
            DocumentAccess.document_id == Document.id,
            flag,
            or_(DocumentAccess.role == user.role, DocumentAccess.class_id.in_(class_ids)),
        )
    )
    if user.role == Role.LECTURER.value:
        return or_(Document.created_by == user.id, rule)
    return rule


def can_view_clause(user: User) -> ColumnElement[bool]:
    return _granted(user, DocumentAccess.can_view)


def students_who_can_view(db: Session, document_ids: set[int]) -> dict[int, set[int]]:
    """Mã tài liệu -> mã những học viên đang được xem. Cùng quy tắc với `_granted`, hỏi theo chiều ngược lại."""
    in_class = select(class_members.c.class_id).where(class_members.c.user_id == User.id).correlate(User)
    rows = db.execute(
        select(DocumentAccess.document_id, User.id)
        .join(User, or_(DocumentAccess.role == User.role, DocumentAccess.class_id.in_(in_class)))
        .where(DocumentAccess.document_id.in_(document_ids), DocumentAccess.can_view)
        .where(User.role == Role.STUDENT.value, User.password_hash != LOCKED)
    )
    result: dict[int, set[int]] = {document_id: set() for document_id in document_ids}
    for document_id, user_id in rows:
        result[document_id].add(user_id)
    return result


def downloadable_ids(db: Session, user: User) -> set[int]:
    return set(db.scalars(select(Document.id).where(_granted(user, DocumentAccess.can_download))))


def can_manage(user: User, document: Document) -> bool:
    """Sửa, xoá, thêm phiên bản, cấp quyền."""
    if user.is_admin:
        return True
    return user.role == Role.LECTURER.value and document.created_by == user.id


def _newest_ready() -> Select[tuple[int]]:
    """Mỗi tài liệu lấy phiên bản MỚI NHẤT ĐÃ XỬ LÝ XONG.

    Khi giảng viên vừa tải bản mới đang xử lý (hoặc xử lý lỗi), bản cũ vẫn tìm được thay vì
    tài liệu biến mất.
    """
    newest = (
        select(DocumentVersion.document_id, func.max(DocumentVersion.version_no).label("version_no"))
        .where(DocumentVersion.status == "ready")
        .group_by(DocumentVersion.document_id)
        .subquery()
    )
    return select(DocumentVersion.id).join(
        newest,
        and_(
            newest.c.document_id == DocumentVersion.document_id,
            newest.c.version_no == DocumentVersion.version_no,
        ),
    )


def searchable_version_ids(db: Session) -> set[int]:
    """Mọi phiên bản cần có trong chỉ mục tìm kiếm, chưa xét quyền của ai."""
    return set(db.scalars(_newest_ready()))


def allowed_version_ids(db: Session, user: User, course_id: int | None = None) -> set[int]:
    """Các phiên bản người dùng được tìm kiếm và hỏi đáp (mô-đun search, rag gọi hàm này)."""
    query = (
        _newest_ready()
        .join(Document, Document.id == DocumentVersion.document_id)
        .where(can_view_clause(user))
    )
    if course_id is not None:
        query = query.where(Document.course_id == course_id)
    return set(db.scalars(query))
