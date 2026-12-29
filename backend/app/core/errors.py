"""Tiện ích lỗi dùng chung."""

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DataError


# Tên hiện cho người dùng của mọi ô nhập, dùng chung cho cả ứng dụng. Thêm ô mới mà quên ghi ở đây thì
# test_field_labels báo lỗi.
FIELD_LABELS = {
    "answers": "Câu trả lời",
    "author": "Tác giả",
    "bio": "Giới thiệu",
    "body": "Nội dung",
    "can_download": "Quyền tải",
    "can_view": "Quyền xem",
    "card_id": "Mã thẻ",
    "card_ids": "Mã thẻ",
    "chapter_id": "Chương",
    "chapters": "Chương",
    "class_id": "Lớp",
    "class_ids": "Lớp",
    "code": "Mã",
    "confirm": "Xác nhận",
    "conversation_id": "Mã cuộc trò chuyện",
    "corrected_answer": "Câu trả lời đúng",
    "course_id": "Học phần",
    "current_password": "Mật khẩu hiện tại",
    "days": "Số ngày",
    "document_id": "Tài liệu",
    "due_at": "Hạn",
    "email": "Email",
    "file": "Tệp",
    "flagged": "Lọc câu trả lời sai",
    "flagged_wrong": "Đánh dấu trả lời sai",
    "full_name": "Họ tên",
    "id": "Mã số",
    "k": "Số kết quả",
    "kind": "Loại tài liệu",
    "license_note": "Căn cứ được phép sử dụng",
    "limit": "Số dòng",
    "locked": "Khoá tài khoản",
    "log_id": "Mã câu hỏi",
    "name": "Tên",
    "new_password": "Mật khẩu mới",
    "note": "Ghi chú",
    "notice_id": "Mã thông báo",
    "order": "Thứ tự",
    "page": "Trang",
    "page_from": "Từ trang",
    "page_no": "Trang",
    "page_to": "Đến trang",
    "password": "Mật khẩu",
    "phone": "Số điện thoại",
    "point_id": "Mã ý tóm tắt",
    "published": "Công bố",
    "q": "Từ khoá",
    "question": "Câu hỏi",
    "role": "Vai trò",
    "set_id": "Mã bộ ôn tập",
    "sha256": "Mã nhận dạng tệp",
    "step": "Bước xác nhận",
    "target": "Số thẻ",
    "title": "Tiêu đề",
    "to_all": "Gửi tất cả",
    "urgent": "Khẩn",
    "user_id": "Người dùng",
    "user_ids": "Người nhận",
    "username": "Tên đăng nhập",
    "version_id": "Mã phiên bản",
    "version_no": "Số phiên bản",
}


def _field_name(loc: tuple[str | int, ...]) -> str:
    """Tên ô bằng tiếng Việt. loc có dạng ("body", "chapters", 0, "title") → "Chương 1 – Tiêu đề"."""
    name = ""
    for part in loc[1:]:  # phần đầu là nơi gửi: body, query, path
        if isinstance(part, int):
            name += f" {part + 1}"  # máy đếm từ 0, người đếm từ 1
        else:
            name += (" – " if name else "") + FIELD_LABELS.get(part, part)
    return name.strip()


def not_implemented(owner: str) -> HTTPException:
    """Trả 501 cho endpoint chưa làm; ghi rõ ai phụ trách để dễ theo dõi."""
    return HTTPException(status.HTTP_501_NOT_IMPLEMENTED, f"Chưa cài đặt — phụ trách: {owner}")


def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    """Đổi lỗi dữ liệu đầu vào thành một câu, đúng hợp đồng `{"detail": "<chuỗi>"}`.

    Mặc định FastAPI trả `detail` là danh sách, giao diện sẽ hiện "[object Object]".
    Chỉ nêu tên ô, không trả lại giá trị người dùng nhập (có thể là mật khẩu).
    """
    # Bộ kiểm tra của nhóm (raise ValueError) đã viết sẵn câu giải thích, dùng luôn câu đó
    if all(e["type"] == "value_error" for e in exc.errors()):
        detail = ". ".join(dict.fromkeys(str(e["ctx"]["error"]) for e in exc.errors()))
        return JSONResponse({"detail": detail}, status_code=422)
    # Thân yêu cầu không phải JSON thì loc là vị trí ký tự hỏng, không phải tên ô
    fields = dict.fromkeys(_field_name(e["loc"]) for e in exc.errors() if e["type"] != "json_invalid")
    names = ", ".join(name for name in fields if name)
    detail = "Dữ liệu gửi lên thiếu hoặc không hợp lệ" + (f": {names}" if names else "")
    return JSONResponse({"detail": detail}, status_code=422)


def _unstorable_value(_: Request, _exc: Exception) -> JSONResponse:
    """Dữ liệu đúng kiểu nhưng CSDL không chứa được. Lỗi ở phía người gửi nên trả 422 thay vì 500.

    Ví dụ: số thứ tự có 20 chữ số trên thanh địa chỉ (SQLite ném OverflowError, PostgreSQL ném DataError), hoặc
    ký tự hỏng chỉ có một nửa của biểu tượng cảm xúc (UnicodeEncodeError).
    """
    return JSONResponse({"detail": "Dữ liệu gửi lên có số quá lớn hoặc ký tự không hợp lệ"}, status_code=422)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, _validation_error)
    for error in (OverflowError, UnicodeEncodeError, DataError):
        app.add_exception_handler(error, _unstorable_value)
