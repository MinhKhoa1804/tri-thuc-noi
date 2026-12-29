"""Nghiệp vụ học liệu: học phần, tài liệu, phiên bản, cấp quyền.

Người trình bày: Khoa. Router chỉ nhận và trả dữ liệu; mọi quy tắc nằm ở đây.
"""

from __future__ import annotations

from typing import BinaryIO

from fastapi import HTTPException, status
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.modules.analytics.models import AccessLog
from app.modules.auth.models import ClassGroup, User
from app.modules.ingest.vn_text import search_key
from app.modules.library import storage
from app.modules.library.models import Chapter, Course, Document, DocumentAccess, DocumentVersion
from app.modules.library.permissions import can_manage, can_view_clause, downloadable_ids
from app.modules.library.schemas import AccessRule, CourseIn, DocumentDetail, DocumentOut, VersionOut


def _not_found(what: str) -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, f"Không tìm thấy {what}")


def _conflict(message: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, message)


def _invalid(message: str) -> HTTPException:
    return HTTPException(422, message)


# ---------- Học phần ----------


def list_courses(db: Session) -> list[Course]:
    return list(db.scalars(select(Course).options(selectinload(Course.chapters)).order_by(Course.code)))


def save_course(db: Session, body: CourseIn, course_id: int | None = None) -> Course:
    """Tạo học phần mới (course_id=None) hoặc sửa học phần đã có.

    Danh sách chương gửi lên là danh sách ĐẦY ĐỦ: chương cũ không có trong đó sẽ bị xoá.
    """
    course = Course() if course_id is None else db.get(Course, course_id)
    if course is None:
        raise _not_found("học phần")
    existing = {c.id: c for c in course.chapters} if course_id else {}
    sent = [c.id for c in body.chapters if c.id is not None]
    if len(sent) != len(set(sent)) or not set(sent) <= existing.keys():
        raise _invalid("Danh sách chương có mã trùng hoặc không thuộc học phần này")
    removed = existing.keys() - set(sent)
    if db.scalar(select(Document.id).where(Document.chapter_id.in_(removed)).limit(1)):
        raise _conflict("Không thể xoá chương đang có tài liệu")

    course.code, course.name = body.code, body.name
    db.add(course)
    try:
        db.flush()  # cần course.id trước khi thêm chương; trùng mã học phần sẽ báo lỗi ở đây
        for item in body.chapters:
            chapter = existing.get(item.id) or Chapter(course_id=course.id)
            chapter.order, chapter.title = item.order, item.title
            db.add(chapter)
        db.flush()
        db.execute(delete(Chapter).where(Chapter.id.in_(removed)))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _conflict(f"Mã học phần {body.code} đã tồn tại") from exc
    db.expire_all()
    return course


def delete_course(db: Session, course_id: int) -> None:
    if db.get(Course, course_id) is None:
        raise _not_found("học phần")
    if db.scalar(select(Document.id).where(Document.course_id == course_id).limit(1)):
        raise _conflict("Không thể xoá học phần đang có tài liệu")
    db.execute(delete(Course).where(Course.id == course_id))  # chương bị xoá theo (ON DELETE CASCADE)
    db.commit()


def check_placement(db: Session, course_id: int, chapter_id: int | None) -> None:
    """Học phần phải có thật, và chương (nếu có) phải thuộc đúng học phần đó."""
    if db.get(Course, course_id) is None:
        raise _not_found("học phần")
    if chapter_id is not None:
        chapter = db.get(Chapter, chapter_id)
        if chapter is None or chapter.course_id != course_id:
            raise _invalid("Chương không thuộc học phần đã chọn")


# ---------- Đọc tài liệu ----------


def _current(document: Document) -> DocumentVersion:
    return next(v for v in document.versions if v.id == document.current_version_id)


def _to_out(document: Document, user: User, can_download: bool) -> DocumentOut:
    return DocumentOut(
        id=document.id,
        course_id=document.course_id,
        chapter_id=document.chapter_id,
        title=document.title,
        author=document.author,
        kind=document.kind,
        license_note=document.license_note,
        current_version=VersionOut.model_validate(_current(document)),
        can_download=can_download,
        can_manage=can_manage(user, document),
    )


def list_documents(
    db: Session, user: User, course_id: int | None, chapter_id: int | None, q: str | None
) -> list[DocumentOut]:
    query = (
        select(Document)
        .where(can_view_clause(user))
        .options(selectinload(Document.versions))
        .order_by(Document.id.desc())
    )
    if course_id is not None:
        query = query.where(Document.course_id == course_id)
    if chapter_id is not None:
        query = query.where(Document.chapter_id == chapter_id)
    documents = db.scalars(query).all()

    if q and q.strip():
        # Lọc nhanh theo tên và tác giả, không phân biệt dấu. Tìm trong nội dung là việc của search.
        keyword = search_key(q)
        documents = [d for d in documents if keyword in search_key(f"{d.title} {d.author}")]

    downloadable = downloadable_ids(db, user)
    return [_to_out(d, user, d.id in downloadable) for d in documents]


def documents_with_file(db: Session, user: User, sha256: str) -> list[Document]:
    """Tài liệu có một phiên bản trùng từng byte với tệp có mã `sha256`.

    Lọc theo quyền xem ngay trong câu lệnh, nên người hỏi không biết được tệp có nằm trong tài liệu riêng tư
    của người khác hay không.
    """
    same = select(DocumentVersion.document_id).where(DocumentVersion.sha256 == sha256)
    return list(db.scalars(select(Document).where(Document.id.in_(same), can_view_clause(user)).order_by(Document.id)))


def get_visible(db: Session, user: User, document_id: int) -> Document:
    """Lấy tài liệu người dùng được xem.

    Không có quyền xem cũng trả 404 như tài liệu không tồn tại, để không lộ rằng nó có thật.
    """
    document = db.scalar(select(Document).where(Document.id == document_id, can_view_clause(user)))
    if document is None:
        raise _not_found("tài liệu")
    return document


def get_managed(db: Session, user: User, document_id: int) -> Document:
    document = get_visible(db, user, document_id)
    if not can_manage(user, document):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ người tải lên hoặc quản trị viên được thực hiện")
    return document


def detail(db: Session, user: User, document: Document) -> DocumentDetail:
    out = _to_out(document, user, document.id in downloadable_ids(db, user))
    rules = [AccessRule.model_validate(a) for a in document.access] if out.can_manage else None
    return DocumentDetail(
        **{name: getattr(out, name) for name in DocumentOut.model_fields},
        versions=[VersionOut.model_validate(v) for v in document.versions],
        access=rules,
    )


def version_for_download(
    db: Session, user: User, document: Document, version_no: int | None
) -> DocumentVersion:
    if document.id not in downloadable_ids(db, user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Bạn chỉ được xem, không được tải tài liệu này")
    if version_no is None:
        return _current(document)
    version = next((v for v in document.versions if v.version_no == version_no), None)
    if version is None:
        raise _not_found("phiên bản")
    return version


# ---------- Tải lên và quản lý ----------


def store_upload(file: BinaryIO, filename: str | None) -> storage.StoredFile:
    try:
        return storage.save(file, filename or "")
    except storage.UnsupportedFile as exc:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, str(exc)) from exc
    except storage.FileTooLarge as exc:
        raise HTTPException(413, str(exc)) from exc


def add_version(
    db: Session, user: User, document: Document, file: BinaryIO, filename: str | None
) -> Document:
    """Lưu tệp và ghi phiên bản kế tiếp. Dùng cho cả tài liệu mới (phiên bản 1) lẫn cập nhật.

    Đĩa và CSDL không có giao dịch chung, nên nếu ghi CSDL hỏng thì phải tự xoá tệp vừa lưu.
    """
    stored = store_upload(file, filename)
    try:
        db.add(document)
        db.flush()  # lấy document.id khi là tài liệu mới
        latest = db.scalar(
            select(DocumentVersion)
            .where(DocumentVersion.document_id == document.id)
            .order_by(DocumentVersion.version_no.desc())
            .limit(1)
        )
        if latest and latest.sha256 == stored.sha256:
            raise _conflict(f"Tệp giống hệt phiên bản {latest.version_no} hiện tại")
        version = DocumentVersion(
            document_id=document.id,
            version_no=latest.version_no + 1 if latest else 1,
            file_path=stored.relative_path,
            file_type=stored.file_type,
            sha256=stored.sha256,
            status="pending",  # mô-đun ingest xử lý nền sau đó
            uploaded_by=user.id,
        )
        db.add(version)
        db.flush()
        document.current_version_id = version.id
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        storage.remove(stored.relative_path)
        # Hai người cùng tải bản mới một lúc: ràng buộc (document_id, version_no) chặn người sau
        raise _conflict("Tài liệu vừa được người khác cập nhật, hãy thử lại") from exc
    except BaseException:
        db.rollback()
        storage.remove(stored.relative_path)
        raise
    db.expire_all()
    return document


def update_document(db: Session, document: Document, changes: dict) -> Document:
    if any(value is None for name, value in changes.items() if name != "chapter_id"):
        raise _invalid("Chỉ được để trống trường chương")
    if changes.get("course_id", document.course_id) != document.course_id:
        changes.setdefault("chapter_id", None)  # chuyển học phần thì chương cũ không còn đúng
    check_placement(
        db,
        changes.get("course_id", document.course_id),
        changes.get("chapter_id", document.chapter_id),
    )
    for name, value in changes.items():
        setattr(document, name, value)
    db.commit()
    return document


def set_access(db: Session, document: Document, rules: list[AccessRule]) -> None:
    """Thay toàn bộ quyền của tài liệu bằng danh sách mới (danh sách rỗng = thu hồi hết)."""
    targets = [(r.role, r.class_id) for r in rules]
    if any((role is None) == (class_id is None) for role, class_id in targets):
        raise _invalid("Mỗi quyền phải chọn đúng một: vai trò hoặc lớp")
    if len(targets) != len(set(targets)):
        raise _invalid("Một vai trò hoặc lớp bị khai báo hai lần")
    if any(r.can_download and not r.can_view for r in rules):
        raise _invalid("Muốn cho tải thì phải cho xem")
    class_ids = {class_id for _, class_id in targets if class_id is not None}
    known = set(db.scalars(select(ClassGroup.id).where(ClassGroup.id.in_(class_ids))))
    if class_ids != known:
        raise _invalid("Có lớp không tồn tại")

    db.execute(delete(DocumentAccess).where(DocumentAccess.document_id == document.id))
    db.add_all(DocumentAccess(document_id=document.id, **r.model_dump()) for r in rules)
    db.commit()


def delete_document(db: Session, document: Document) -> None:
    """Xoá tài liệu cùng mọi phiên bản, quyền, văn bản đã trích xuất và tệp trên đĩa."""
    paths = [v.file_path for v in document.versions]
    # Giữ lại nhật ký truy cập để số liệu thống kê không bị hụt, chỉ bỏ liên kết
    db.execute(update(AccessLog).where(AccessLog.document_id == document.id).values(document_id=None))
    db.execute(delete(Document).where(Document.id == document.id))
    db.commit()
    for path in paths:  # xoá tệp sau cùng: CSDL lỗi thì tệp vẫn còn nguyên
        storage.remove(path)
