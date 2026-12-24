"""Tiện ích lỗi dùng chung."""

from fastapi import HTTPException, status


def not_implemented(owner: str) -> HTTPException:
    """Trả 501 cho endpoint chưa làm; ghi rõ ai phụ trách để dễ theo dõi."""
    return HTTPException(status.HTTP_501_NOT_IMPLEMENTED, f"Chưa cài đặt — phụ trách: {owner}")
