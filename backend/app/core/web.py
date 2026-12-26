"""Cho máy chủ phục vụ luôn giao diện đã đóng gói, để người dùng chỉ cần một địa chỉ (không cần Vite)."""

from __future__ import annotations

import mimetypes
from pathlib import Path

from fastapi import FastAPI
from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

# Windows lấy kiểu tệp từ registry, có máy ghi .js là text/plain và trình duyệt sẽ không chạy
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("application/manifest+json", ".webmanifest")

_PAGE_HEADERS = {
    "Cache-Control": "no-cache",  # luôn hỏi lại trang chính, để có bản mới là dùng ngay
    "X-Frame-Options": "DENY",  # không cho trang khác nhúng vào để lừa người dùng bấm
    "X-Robots-Tag": "noindex",  # không cho công cụ tìm kiếm đưa vào kết quả
}


class _SinglePageFiles(StaticFiles):
    """Địa chỉ như /study/5 do React xử lý, không có tệp tương ứng, nên trả về trang chính."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            response = await super().get_response(path, scope)
        except HTTPException as error:
            # API gõ sai hoặc thiếu tệp mã thì phải báo 404, không được trả trang chính
            if error.status_code != 404 or scope["path"].startswith(("/api/", "/assets/")):
                raise
            response = await super().get_response("index.html", scope)
        if response.headers.get("content-type", "").startswith("text/html"):
            response.headers.update(_PAGE_HEADERS)
        return response


def serve_frontend(app: FastAPI, folder: Path) -> None:
    """Gọi sau khi đã thêm mọi API, vì phần này nhận tất cả địa chỉ còn lại."""
    app.mount("/", _SinglePageFiles(directory=folder, html=True), name="frontend")
