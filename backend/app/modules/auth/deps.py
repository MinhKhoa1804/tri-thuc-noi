"""Dependency phân quyền dùng cho mọi mô-đun.

Cách dùng trong router khác:
    from app.modules.auth.deps import CurrentUser, require_role

    @router.get("/documents")
    def list_documents(user: CurrentUser): ...

    @router.post("/documents", dependencies=[Depends(require_role(Role.LECTURER))])
    def create_document(...): ...
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.contracts import Role
from app.core.db import get_db
from app.core.security import LOCKED, decode_access_token, password_stamp
from app.modules.auth.models import User

_bearer = HTTPBearer(auto_error=False, description="Token lấy từ /api/auth/login")


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Đọc header Authorization: Bearer <token> và trả về người dùng.

    Luôn đọc lại người dùng từ CSDL (không tin vai trò ghi trong token), nhờ đó khi
    quản trị đổi vai trò, khoá hoặc xoá tài khoản thì có hiệu lực ngay.
    """
    unauthorized = HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Chưa đăng nhập hoặc phiên đăng nhập đã hết hạn",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise unauthorized
    user = db.get(User, int(payload["sub"]))
    if user is None or user.password_hash == LOCKED:
        raise unauthorized
    if payload.get("pwd") != password_stamp(user.password_hash):  # mật khẩu đã đổi sau khi cấp token
        raise unauthorized
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(*roles: Role) -> Callable[[User], User]:
    """Chỉ cho phép các vai trò được liệt kê; hai loại quản trị viên luôn được phép."""
    allowed = {r.value for r in roles}

    def checker(user: CurrentUser) -> User:
        if not user.is_admin and user.role not in allowed:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Bạn không có quyền thực hiện thao tác này")
        return user

    return checker
