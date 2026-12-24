"""Đăng nhập (JWT) và thông tin người dùng hiện tại. Người trình bày: Khoa."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.auth.deps import CurrentUser
from app.modules.auth.models import User

router = APIRouter(prefix="/auth", tags=["auth"])

# Dùng khi tên đăng nhập không tồn tại: vẫn tốn thời gian băm như bình thường,
# để kẻ tấn công không đoán được tài khoản nào có thật qua thời gian phản hồi.
_DUMMY_HASH = hash_password("khong-ton-tai")


class LoginIn(BaseModel):
    username: str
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


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Annotated[Session, Depends(get_db)]) -> TokenOut:
    user = db.scalar(select(User).where(User.username == body.username.strip()))
    password_ok = verify_password(body.password, user.password_hash if user else _DUMMY_HASH)
    if user is None or not password_ok:
        # Cùng một thông báo cho cả hai trường hợp, không tiết lộ tài khoản có tồn tại hay không
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sai tên đăng nhập hoặc mật khẩu")
    return TokenOut(access_token=create_access_token(user.id, user.role))


@router.get("/me", response_model=MeOut)
def me(user: CurrentUser) -> MeOut:
    return MeOut(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        role=user.role,
        class_ids=[c.id for c in user.classes],
    )
