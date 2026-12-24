"""Băm mật khẩu và tạo/giải mã JWT.

- Mật khẩu: bcrypt (có muối ngẫu nhiên, cố ý chậm để chống dò mật khẩu).
  Không bao giờ lưu mật khẩu gốc.
- JWT: chuỗi ký bằng HS256 chứa id người dùng, vai trò và hạn dùng. Server không cần
  lưu phiên; chỉ cần kiểm tra chữ ký bằng JWT_SECRET.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.core.config import settings

ALGORITHM = "HS256"
_MAX_PASSWORD_BYTES = 72  # giới hạn của thuật toán bcrypt
LOCKED = "!"  # đặt vào password_hash của tài khoản bị khoá: không mật khẩu nào băm ra được chuỗi này


def hash_password(password: str) -> str:
    raw = password.encode("utf-8")
    if len(raw) > _MAX_PASSWORD_BYTES:
        raise ValueError("Mật khẩu quá dài (tối đa 72 byte)")
    return bcrypt.hashpw(raw, bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    raw = password.encode("utf-8")
    if len(raw) > _MAX_PASSWORD_BYTES or password_hash == LOCKED:
        return False
    return bcrypt.checkpw(raw, password_hash.encode("ascii"))


def password_stamp(password_hash: str) -> str:
    """Dấu vết của mật khẩu hiện tại, ghi vào token. Đổi mật khẩu hoặc khoá tài khoản thì dấu vết khác đi,
    nên mọi token cấp trước đó mất hiệu lực. Đây là bản băm của bản băm, không suy ngược ra mật khẩu được.
    """
    return hashlib.sha256(password_hash.encode("ascii")).hexdigest()[:16]


def create_access_token(user_id: int, role: str, password_hash: str) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "role": role,
        "pwd": password_stamp(password_hash),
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
