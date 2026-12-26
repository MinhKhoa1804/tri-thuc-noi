"""Gọi mô hình ngôn ngữ chạy cục bộ bằng Ollama. Câu hỏi và học liệu không rời khỏi máy chủ.

Người trình bày: Nguyễn Đức Anh.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import httpx

from app.core.config import settings


class LlmUnavailable(RuntimeError):
    """Không gọi được mô hình ngôn ngữ. Nội dung lỗi hiện được cho người dùng."""


def _body(system: str, user: str, fields: dict[str, dict[str, Any]], max_tokens: int, stream: bool) -> dict[str, Any]:
    return {
        "model": settings.llm_model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "format": {"type": "object", "properties": fields, "required": list(fields)},
        "stream": stream,
        "keep_alive": "30m",  # giữ mô hình trong RAM để câu hỏi sau không phải nạp lại
        "options": {
            "temperature": 0,  # luôn chọn từ có xác suất cao nhất: bám ngữ cảnh, ít bịa hơn
            "num_ctx": 4096,  # đủ cho 4 đoạn 800 ký tự cộng câu trả lời
            "num_predict": max_tokens,  # giới hạn độ dài trả lời, để câu hỏi không chiếm máy quá lâu
        },
    }


@contextmanager
def _ollama() -> Iterator[httpx.Client]:
    """Mở kết nối tới Ollama và đổi mọi lỗi thành LlmUnavailable có nội dung dễ hiểu."""
    try:
        # Kết nối phải nhanh; sinh chữ trên CPU thì có thể rất lâu
        timeout = httpx.Timeout(settings.llm_timeout, connect=5)
        # trust_env=False: không đi qua proxy của hệ thống, vì Ollama chạy ngay trên máy này
        with httpx.Client(base_url=settings.ollama_url, timeout=timeout, trust_env=False) as client:
            yield client
    except httpx.ReadTimeout as exc:
        raise LlmUnavailable("Trợ lý trả lời quá lâu, bạn thử lại sau") from exc
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        raise LlmUnavailable("Trợ lý tạm thời không hoạt động, bạn thử lại sau") from exc


def _check(response: httpx.Response) -> None:
    if response.status_code == 404:
        raise LlmUnavailable(f"Chưa tải mô hình ngôn ngữ, hãy chạy: ollama pull {settings.llm_model}")
    response.raise_for_status()


def generate(
    system: str, user: str, fields: dict[str, dict[str, Any]], max_tokens: int = 400
) -> dict[str, Any]:
    """Gửi prompt tới Ollama, chờ trả lời xong và trả về các trường mô hình đã điền.

    fields là tên và kiểu từng trường (JSON Schema). Ollama chỉ cho mô hình sinh chữ khớp khuôn này
    và theo đúng thứ tự khai báo, nên kết quả luôn đọc được bằng máy.
    """
    with _ollama() as client:
        response = client.post("/api/chat", json=_body(system, user, fields, max_tokens, stream=False))
        _check(response)
        return json.loads(response.json()["message"]["content"])


def parse_partial(raw: str) -> dict[str, Any] | None:
    """Đọc JSON đang viết dở bằng cách thử đóng nốt chuỗi và ngoặc. None nếu đang dở ở chỗ không đóng được."""
    for ending in ("", '"}', "}"):
        try:
            return json.loads(raw + ending)
        except ValueError:
            continue
    return None


def stream(
    system: str, user: str, fields: dict[str, dict[str, Any]], max_tokens: int = 400
) -> Iterator[dict[str, Any]]:
    """Như generate, nhưng trả về các trường đã điền được tới lúc đó, mỗi khi mô hình viết thêm chữ.

    Giá trị cuối cùng luôn là kết quả đầy đủ; mô hình bị cắt giữa chừng thì ném LlmUnavailable.
    """
    raw = ""
    with _ollama() as client:
        body = _body(system, user, fields, max_tokens, stream=True)
        with client.stream("POST", "/api/chat", json=body) as response:
            _check(response)
            for line in response.iter_lines():
                piece = json.loads(line)["message"]["content"] if line else ""
                raw += piece
                partial = parse_partial(raw) if piece else None
                if partial is not None:
                    yield partial
        yield json.loads(raw)
