"""Băm mật khẩu và tạo/giải mã JWT.

- Mật khẩu: bcrypt (có muối ngẫu nhiên, cố ý chậm để chống dò mật khẩu).
  Không bao giờ lưu mật khẩu gốc.
- JWT: chuỗi ký bằng HS256 chứa id người dùng, vai trò và hạn dùng. Server không cần
  lưu phiên; chỉ cần kiểm tra chữ ký bằng JWT_SECRET.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.core.config import settings

ALGORITHM = "HS256"
_MAX_PASSWORD_BYTES = 72  # giới hạn của thuật toán bcrypt


def hash_password(password: str) -> str:
    raw = password.encode("utf-8")
    if len(raw) > _MAX_PASSWORD_BYTES:
        raise ValueError("Mật khẩu quá dài (tối đa 72 byte)")
    return bcrypt.hashpw(raw, bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    raw = password.encode("utf-8")
    if len(raw) > _MAX_PASSWORD_BYTES:
        return False
    return bcrypt.checkpw(raw, password_hash.encode("ascii"))


def create_access_token(user_id: int, role: str) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict | None:
    """Trả payload nếu token hợp lệ và còn hạn; ngược lại trả None."""
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None
