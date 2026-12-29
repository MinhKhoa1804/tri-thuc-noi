"""Đăng nhập (JWT) và thông tin người dùng hiện tại. Người trình bày: Khoa."""

from __future__ import annotations

import re
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import AfterValidator, BaseModel, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.auth.deps import CurrentUser
from app.modules.auth.login_guard import guard, password_guard
from app.modules.auth.models import User, UserProfile

router = APIRouter(prefix="/auth", tags=["auth"])

# Dùng khi tên đăng nhập không tồn tại: vẫn tốn thời gian băm như bình thường,
# để kẻ tấn công không đoán được tài khoản nào có thật qua thời gian phản hồi.
_DUMMY_HASH = hash_password("khong-ton-tai")


def check_password(value: str) -> str:
    if len(value) < 8 or len(value.encode("utf-8")) > 72:  # 72 byte là giới hạn của bcrypt
        raise ValueError("Mật khẩu phải có từ 8 ký tự và không quá 72 byte")
    return value


Password = Annotated[str, AfterValidator(check_password)]  # mật khẩu MỚI; mật khẩu cũ khi đăng nhập thì không kiểm tra


class PasswordChange(BaseModel):
    current_password: str
    new_password: Password


class LoginIn(BaseModel):
    username: Annotated[str, StringConstraints(max_length=100)]
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class MeOut(BaseModel):
    id: int
    username: str
    full_name: str
    role: str
    class_ids: list[int]


def _check_email(value: str) -> str:
    if value and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@.]+", value):
        raise ValueError("Email không đúng dạng, ví dụ: ten@example.com")
    return value


def _check_phone(value: str) -> str:
    if value and not (re.fullmatch(r"\+?[\d .-]+", value) and 8 <= len(re.sub(r"\D", "", value)) <= 15):
        raise ValueError("Số điện thoại phải có từ 8 đến 15 chữ số")
    return value


class ProfileIn(BaseModel):
    """Để chuỗi rỗng là xoá thông tin đó."""

    email: Annotated[str, StringConstraints(strip_whitespace=True, max_length=254), AfterValidator(_check_email)]
    phone: Annotated[str, StringConstraints(strip_whitespace=True, max_length=20), AfterValidator(_check_phone)]
    bio: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]


class ProfileOut(BaseModel):
    username: str
    full_name: str
    role: str
    classes: list[str]  # tên các lớp
    email: str
    phone: str
    bio: str


def _too_many_attempts(wait: int) -> HTTPException:
    return HTTPException(
        status.HTTP_429_TOO_MANY_REQUESTS,
        f"Sai mật khẩu quá nhiều lần. Hãy thử lại sau {(wait + 59) // 60} phút.",
        headers={"Retry-After": str(wait)},
    )


def confirm_password(user: User, password: str, message: str) -> None:
    """Người đang đăng nhập nhập lại mật khẩu của mình trước một việc quan trọng.

    Giới hạn số lần thử: ai mượn được máy đang mở sẵn cũng không dò ra mật khẩu ở đây.
    """
    key = str(user.id)
    if wait := password_guard.try_enter(key):
        raise _too_many_attempts(wait)
    if not verify_password(password, user.password_hash):
        # 422 chứ không phải 401: phiên đăng nhập vẫn còn, giao diện không được đẩy về trang đăng nhập
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, message)
    password_guard.succeeded(key)


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Annotated[Session, Depends(get_db)]) -> TokenOut:
    # Không phân biệt hoa thường, vì bàn phím điện thoại hay tự viết hoa chữ đầu ("Hv01"). Bộ đếm lần sai cũng dùng
    # tên viết thường, nếu không thì mỗi kiểu viết hoa lại được thêm một lượt thử.
    username = body.username.strip().lower()
    if wait := guard.try_enter(username):
        raise _too_many_attempts(wait)
    user = db.scalar(select(User).where(func.lower(User.username) == username))
    password_ok = verify_password(body.password, user.password_hash if user else _DUMMY_HASH)
    if user is None or not password_ok:
        # Cùng một thông báo cho cả hai trường hợp, không tiết lộ tài khoản có tồn tại hay không
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sai tên đăng nhập hoặc mật khẩu")
    guard.succeeded(username)
    return TokenOut(access_token=create_access_token(user.id, user.role, user.password_hash))


@router.post("/password", response_model=TokenOut)
def change_password(body: PasswordChange, user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> TokenOut:
    """Tự đổi mật khẩu. Token cũ ở mọi máy mất hiệu lực; trả token mới để máy này khỏi phải đăng nhập lại."""
    confirm_password(user, body.current_password, "Mật khẩu hiện tại không đúng")
    user.password_hash = hash_password(body.new_password)
    db.commit()
    return TokenOut(access_token=create_access_token(user.id, user.role, user.password_hash))


@router.get("/me", response_model=MeOut)
def me(user: CurrentUser) -> MeOut:
    return MeOut(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        role=user.role,
        class_ids=[c.id for c in user.classes],
    )


def _profile_out(user: User, profile: UserProfile | None) -> ProfileOut:
    return ProfileOut(
        username=user.username,
        full_name=user.full_name,
        role=user.role,
        classes=[c.name for c in user.classes],
        email=profile.email if profile else "",
        phone=profile.phone if profile else "",
        bio=profile.bio if profile else "",
    )


@router.get("/profile")
def get_profile(user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> ProfileOut:
    return _profile_out(user, db.get(UserProfile, user.id))


@router.put("/profile")
def save_profile(body: ProfileIn, user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> ProfileOut:
    """Chỉ sửa thông tin phụ của chính mình.

    Họ tên, vai trò, lớp do quản trị viên quản lý: họ tên hiện trong nhật ký hỏi đáp mà giảng viên xem lại,
    tự đổi được thì có thể giả tên người khác.
    """
    user_id = user.id
    try:
        profile = db.merge(UserProfile(user_id=user_id, **body.model_dump()))
        db.commit()
    except IntegrityError:  # lần lưu đầu tiên mà gửi hai yêu cầu cùng lúc: hồ sơ vừa được tạo, giờ chỉ việc sửa
        db.rollback()
        profile = db.merge(UserProfile(user_id=user_id, **body.model_dump()))
        db.commit()
    return _profile_out(user, profile)
