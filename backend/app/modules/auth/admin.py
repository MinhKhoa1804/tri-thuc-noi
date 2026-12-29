"""Quản trị tài khoản và lớp. Người trình bày: Khoa. Giải thích: docs/giai_thich/auth.md

Có đúng một quản trị viên tối cao (`admin`) và nhiều đồng quản trị viên (`co_admin`). Đồng quản trị viên làm
được mọi việc, trừ thêm, sửa, khoá, xoá quản trị viên khác. Không ai tự khoá, xoá hay đổi vai trò của mình,
nên quyền tối cao chỉ rời khỏi một người bằng cách chuyển cho người khác (`transfer_admin`).
"""

from __future__ import annotations

import base64
import os
from concurrent.futures import ThreadPoolExecutor
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, StringConstraints
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.contracts import Role
from app.core.db import get_db
from app.core.security import LOCKED, hash_password, verify_password
from app.modules.auth import roster
from app.modules.auth.deps import CurrentUser, require_role
from app.modules.auth.models import ClassGroup, User, class_members
from app.modules.auth.router import Password
from app.modules.ingest.vn_text import search_key
from app.modules.library.models import Document, DocumentAccess

PAGE_SIZE = 50

router = APIRouter(tags=["admin"], dependencies=[Depends(require_role(Role.ADMIN))])
Db = Annotated[Session, Depends(get_db)]


Username = Annotated[str, StringConstraints(strip_whitespace=True, pattern=f"^{roster.USERNAME.pattern}$")]
FullName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]
RoleName = Literal["admin", "co_admin", "lecturer", "student"]


class UserIn(BaseModel):
    username: Username
    full_name: FullName
    role: RoleName
    password: Password
    class_ids: list[int] = []


class UserPatch(BaseModel):
    """Chỉ những trường được gửi lên mới bị thay đổi. Đặt mật khẩu mới cũng là mở khoá tài khoản."""

    full_name: FullName | None = None
    role: RoleName | None = None
    password: Password | None = None
    class_ids: list[int] | None = None
    locked: Literal[True] | None = None


class TransferIn(BaseModel):
    user_id: int
    password: str  # mật khẩu của người đang chuyển quyền


class UserOut(BaseModel):
    id: int
    username: str
    full_name: str
    role: str
    class_ids: list[int]
    locked: bool


class UserPage(BaseModel):
    items: list[UserOut]
    total: int


class ClassIn(BaseModel):
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)]
    name: FullName


class ClassDetail(ClassIn):
    id: int
    member_count: int


class ImportRow(BaseModel):
    line: int
    username: str
    full_name: str
    status: Literal["new", "add", "member", "error"]  # tạo tài khoản | chỉ thêm vào lớp | đã ở trong lớp | bỏ qua
    note: str = ""


class ImportResult(BaseModel):
    rows: list[ImportRow]
    done: bool  # False: mới xem trước, chưa ghi gì
    accounts_file: str | None = None  # tệp .xlsx dạng base64, chỉ có khi vừa tạo tài khoản mới


def _conflict(message: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, message)


def _forbidden(message: str) -> HTTPException:
    return HTTPException(status.HTTP_403_FORBIDDEN, message)


# ---------- Quyền giữa các quản trị viên ----------


def _check_target(actor: User, target: User) -> None:
    """Đồng quản trị viên không động tới quản trị viên khác (được sửa tên, lớp của chính mình)."""
    if target.is_admin and target.id != actor.id and actor.role != Role.ADMIN.value:
        raise _forbidden("Chỉ quản trị viên tối cao được sửa, khoá hoặc xoá quản trị viên khác")


def _check_new_role(actor: User, role: str) -> None:
    if role == Role.ADMIN.value:
        raise _conflict("Chỉ có một quản trị viên tối cao, hãy dùng chức năng chuyển quyền")
    if role == Role.CO_ADMIN.value and actor.role != Role.ADMIN.value:
        raise _forbidden("Chỉ quản trị viên tối cao được thêm đồng quản trị viên")


@router.post("/admin/transfer", status_code=204)
def transfer_admin(body: TransferIn, db: Db, admin: CurrentUser) -> None:
    """Chuyển quyền tối cao cho một đồng quản trị viên; người chuyển thành đồng quản trị viên."""
    if admin.role != Role.ADMIN.value:
        raise _forbidden("Chỉ quản trị viên tối cao được chuyển quyền")
    if not verify_password(body.password, admin.password_hash):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Mật khẩu của bạn không đúng")
    # Hai lệnh UPDATE có điều kiện trong một giao dịch: hai yêu cầu cùng lúc thì yêu cầu đến sau
    # không khớp điều kiện nữa, nên không bao giờ có hai người cùng giữ quyền hoặc không ai giữ.
    gave = db.execute(
        update(User).where(User.id == admin.id, User.role == Role.ADMIN.value).values(role=Role.CO_ADMIN.value)
    )
    took = db.execute(
        update(User)
        .where(User.id == body.user_id, User.id != admin.id)
        .where(User.role == Role.CO_ADMIN.value, User.password_hash != LOCKED)
        .values(role=Role.ADMIN.value)
    )
    if gave.rowcount != 1 or took.rowcount != 1:
        db.rollback()
        raise _conflict("Chỉ chuyển được cho một đồng quản trị viên đang hoạt động")
    db.commit()


def keep_one_admin(db: Session) -> None:
    """Chạy khi khởi động. CSDL cũ có thể có nhiều `admin` ngang quyền: giữ người tạo sớm nhất còn dùng được."""
    admins = list(db.scalars(select(User).where(User.role == Role.ADMIN.value).order_by(User.id)))
    admins.sort(key=lambda user: user.password_hash == LOCKED)  # sắp xếp ổn định: người bị khoá xuống cuối
    for user in admins[1:]:
        user.role = Role.CO_ADMIN.value
    db.commit()


# ---------- Người dùng ----------


def _user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        role=user.role,
        class_ids=sorted(group.id for group in user.classes),
        locked=user.password_hash == LOCKED,
    )


def _get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy người dùng")
    return user


def _classes(db: Session, ids: list[int]) -> list[ClassGroup]:
    groups = list(db.scalars(select(ClassGroup).where(ClassGroup.id.in_(ids))))
    if len(groups) != len(set(ids)):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Có lớp không tồn tại")
    return groups


@router.get("/admin/users")
def list_users(
    db: Db,
    q: Annotated[str, Query(max_length=128)] = "",
    role: RoleName | None = None,
    class_id: int | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
) -> UserPage:
    query = select(User)
    if keyword := search_key(q):
        # So bằng Python vì hàm lower() của SQLite không hiểu chữ có dấu: "đức" sẽ không khớp "Đức". O(số người dùng)
        names = db.execute(select(User.id, User.username, User.full_name))
        found = [id_ for id_, *parts in names if keyword in search_key(" ".join(parts))]
        query = query.where(User.id.in_(found))
    if role is not None:
        query = query.where(User.role == role)
    if class_id is not None:
        query = query.where(User.classes.any(ClassGroup.id == class_id))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(
        query.options(selectinload(User.classes))
        .order_by(User.username)
        .limit(PAGE_SIZE)
        .offset((page - 1) * PAGE_SIZE)
    )
    return UserPage(items=[_user_out(user) for user in rows], total=total)


@router.post("/admin/users", status_code=201)
def create_user(body: UserIn, db: Db, admin: CurrentUser) -> UserOut:
    _check_new_role(admin, body.role)
    # So không phân biệt hoa thường, để không có hai tài khoản "HV01" và "hv01" dễ nhầm
    if db.scalar(select(User.id).where(func.lower(User.username) == body.username.lower())):
        raise _conflict("Tên đăng nhập đã được dùng")
    user = User(
        username=body.username,
        full_name=body.full_name,
        role=body.role,
        password_hash=hash_password(body.password),
        classes=_classes(db, body.class_ids),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:  # hai yêu cầu cùng lúc
        db.rollback()
        raise _conflict("Tên đăng nhập đã được dùng") from exc
    return _user_out(user)


@router.patch("/admin/users/{user_id}")
def update_user(user_id: int, body: UserPatch, db: Db, admin: CurrentUser) -> UserOut:
    user = _get_user(db, user_id)
    _check_target(admin, user)
    if user.id == admin.id and (body.locked or body.role not in (None, user.role)):
        raise _conflict("Bạn không thể tự khoá hoặc tự đổi vai trò của mình")
    if body.role not in (None, user.role):
        _check_new_role(admin, body.role)
    if body.locked and body.password is not None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Không thể vừa khoá vừa đặt mật khẩu mới"
        )
    if body.role == Role.STUDENT.value and user.role != body.role:
        # Người tải lên luôn quản lý được tài liệu của mình, nên không để học viên giữ quyền đó
        if db.scalar(select(Document.id).where(Document.created_by == user.id).limit(1)):
            raise _conflict("Người này đang quản lý tài liệu nên không chuyển thành học viên được")
    if body.class_ids is not None:
        user.classes = _classes(db, body.class_ids)
    if body.full_name is not None:
        user.full_name = body.full_name
    if body.role is not None:
        user.role = body.role
    if body.password is not None:
        user.password_hash = hash_password(body.password)
    if body.locked:
        user.password_hash = LOCKED
    db.commit()
    return _user_out(user)


@router.delete("/admin/users/{user_id}", status_code=204)
def delete_user(user_id: int, db: Db, admin: CurrentUser) -> None:
    """Chỉ xoá được tài khoản chưa có hoạt động nào, để nhật ký và tài liệu không mất chủ."""
    user = _get_user(db, user_id)
    if user.id == admin.id:
        raise _conflict("Bạn không thể tự xoá tài khoản của mình")
    _check_target(admin, user)
    try:
        db.execute(delete(User).where(User.id == user.id))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _conflict(
            "Tài khoản đã có tài liệu, thông báo đã gửi hoặc nhật ký nên không xoá được, hãy khoá tài khoản"
        ) from exc


# ---------- Lớp ----------


def _class_out(db: Session, group: ClassGroup) -> ClassDetail:
    count = select(func.count()).where(class_members.c.class_id == group.id)
    return ClassDetail(id=group.id, code=group.code, name=group.name, member_count=db.scalar(count))


def _save_class(db: Session, group: ClassGroup, body: ClassIn) -> ClassDetail:
    group.code, group.name = body.code, body.name
    db.add(group)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _conflict("Mã lớp đã được dùng") from exc
    return _class_out(db, group)


def _get_class(db: Session, class_id: int) -> ClassGroup:
    group = db.get(ClassGroup, class_id)
    if group is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy lớp")
    return group


@router.get("/admin/classes")
def list_classes(db: Db) -> list[ClassDetail]:
    count = func.count(class_members.c.user_id)
    rows = db.execute(
        select(ClassGroup, count)
        .outerjoin(class_members, class_members.c.class_id == ClassGroup.id)
        .group_by(ClassGroup.id)
        .order_by(ClassGroup.code)
    )
    return [ClassDetail(id=group.id, code=group.code, name=group.name, member_count=n) for group, n in rows]


@router.post("/admin/classes", status_code=201)
def create_class(body: ClassIn, db: Db) -> ClassDetail:
    return _save_class(db, ClassGroup(), body)


@router.put("/admin/classes/{class_id}")
def update_class(class_id: int, body: ClassIn, db: Db) -> ClassDetail:
    return _save_class(db, _get_class(db, class_id), body)


@router.delete("/admin/classes/{class_id}", status_code=204)
def delete_class(class_id: int, db: Db) -> None:
    """Xoá lớp chỉ gỡ thành viên khỏi lớp, không xoá tài khoản."""
    group = _get_class(db, class_id)
    if db.scalar(select(DocumentAccess.id).where(DocumentAccess.class_id == group.id).limit(1)):
        raise _conflict("Lớp đang được cấp quyền xem tài liệu nên không xoá được, hãy gỡ quyền trước")
    db.execute(delete(ClassGroup).where(ClassGroup.id == group.id))
    db.commit()


# ---------- Nhập danh sách lớp ----------


def _compare(db: Session, group: ClassGroup, students: list[roster.Student]) -> list[tuple[ImportRow, User | None]]:
    """So danh sách trong tệp với tài khoản đã có. Không sửa gì."""
    names = [student.username.lower() for student in students if not student.error]
    query = select(User).where(func.lower(User.username).in_(names)).options(selectinload(User.classes))
    known = {user.username.lower(): user for user in db.scalars(query)}
    result = []
    for student in students:
        user = None if student.error else known.get(student.username.lower())
        state, note = "new", student.error
        if student.error:
            state = "error"
        elif user is not None and user.role != Role.STUDENT.value:
            state, note = "error", "Mã này là tài khoản của giảng viên hoặc quản trị viên"
        elif user is not None:
            state = "member" if group in user.classes else "add"
            if user.full_name.casefold() != student.full_name.casefold():
                note = f"Tên trong hệ thống là {user.full_name}, được giữ nguyên"
        row = ImportRow(
            line=student.line, username=student.username, full_name=student.full_name, status=state, note=note
        )
        result.append((row, user))
    return result


@router.post("/admin/classes/{class_id}/import")
def import_class(
    class_id: int,
    db: Db,
    file: Annotated[UploadFile, File()],
    confirm: Annotated[bool, Form()] = False,
) -> ImportResult:
    """Nhập học viên từ tệp Excel. confirm=False chỉ để xem trước.

    Dòng có lỗi thì bỏ qua, các dòng khác vẫn nhập. Chỉ thêm, không gỡ ai khỏi lớp.
    """
    group = _get_class(db, class_id)
    try:
        students = roster.read(file.file.read(roster.MAX_BYTES + 1))
    except roster.RosterError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc
    compared = _compare(db, group, students)
    rows = [row for row, _ in compared]
    if not confirm:
        return ImportResult(rows=rows, done=False)

    new = [row for row in rows if row.status == "new"]
    passwords = [roster.new_password() for _ in new]
    # bcrypt cố ý chậm (khoảng 0,25 giây một mật khẩu) nhưng nhả khoá GIL, nên chạy song song nhanh hơn hẳn
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as pool:
        hashes = list(pool.map(hash_password, passwords))
    for row, password_hash in zip(new, hashes, strict=True):
        db.add(
            User(
                username=row.username, full_name=row.full_name, role=Role.STUDENT.value,
                password_hash=password_hash, classes=[group],
            )
        )  # fmt: skip
    for row, user in compared:
        if row.status == "add":
            user.classes.append(group)
    try:
        db.commit()  # một giao dịch: hoặc nhập được cả danh sách, hoặc không ghi gì
    except IntegrityError as exc:
        db.rollback()
        raise _conflict("Danh sách vừa bị thay đổi ở nơi khác, hãy xem trước lại") from exc
    accounts = [(row.username, row.full_name, password) for row, password in zip(new, passwords, strict=True)]
    content = roster.accounts_file(group.code, accounts) if accounts else None
    return ImportResult(rows=rows, done=True, accounts_file=content and base64.b64encode(content).decode("ascii"))
