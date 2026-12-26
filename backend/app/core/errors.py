"""Tiện ích lỗi dùng chung."""

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def not_implemented(owner: str) -> HTTPException:
    """Trả 501 cho endpoint chưa làm; ghi rõ ai phụ trách để dễ theo dõi."""
    return HTTPException(status.HTTP_501_NOT_IMPLEMENTED, f"Chưa cài đặt — phụ trách: {owner}")


def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    """Đổi lỗi dữ liệu đầu vào thành một câu, đúng hợp đồng `{"detail": "<chuỗi>"}`.

    Mặc định FastAPI trả `detail` là danh sách, giao diện sẽ hiện "[object Object]".
    Chỉ nêu tên trường, không trả lại giá trị người dùng nhập (có thể là mật khẩu).
    """
    # Bộ kiểm tra của nhóm (raise ValueError) đã viết sẵn câu giải thích, dùng luôn câu đó
    if all(e["type"] == "value_error" for e in exc.errors()):
        detail = ". ".join(dict.fromkeys(str(e["ctx"]["error"]) for e in exc.errors()))
        return JSONResponse({"detail": detail}, status_code=422)
    # loc có dạng ("body", "username") hoặc ("query", "q"); bỏ phần đầu
    fields = dict.fromkeys(".".join(map(str, e["loc"][1:])) for e in exc.errors())
    names = ", ".join(name for name in fields if name)
    detail = "Dữ liệu gửi lên thiếu hoặc không hợp lệ" + (f": {names}" if names else "")
    return JSONResponse({"detail": detail}, status_code=422)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, _validation_error)
