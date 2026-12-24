"""Đăng nhập (JWT) và thông tin người dùng hiện tại. Phụ trách: Khoa."""

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.errors import not_implemented

router = APIRouter(prefix="/auth", tags=["auth"])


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
def login(body: LoginIn) -> TokenOut:
    raise not_implemented("Khoa")


@router.get("/me", response_model=MeOut)
def me() -> MeOut:
    raise not_implemented("Khoa")
