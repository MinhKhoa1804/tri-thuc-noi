"""Gọi mô hình ngôn ngữ chạy cục bộ bằng Ollama. Câu hỏi và học liệu không rời khỏi máy chủ.

Người trình bày: Nguyễn Đức Anh.
"""

from __future__ import annotations

import json
from typing import Any

import httpx

from app.core.config import settings


class LlmUnavailable(RuntimeError):
    """Không gọi được mô hình ngôn ngữ. Nội dung lỗi hiện được cho người dùng."""


def generate(
    system: str, user: str, fields: dict[str, dict[str, Any]], max_tokens: int = 400
) -> dict[str, Any]:
    """Gửi prompt tới Ollama, chờ trả lời xong và trả về các trường mô hình đã điền.

    fields là tên và kiểu từng trường (JSON Schema). Ollama chỉ cho mô hình sinh chữ khớp khuôn này
    và theo đúng thứ tự khai báo, nên kết quả luôn đọc được bằng máy.
    """
    body = {
        "model": settings.llm_model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "format": {"type": "object", "properties": fields, "required": list(fields)},
        "stream": False,
        "keep_alive": "30m",  # giữ mô hình trong RAM để câu hỏi sau không phải nạp lại
        "options": {
            "temperature": 0,  # luôn chọn từ có xác suất cao nhất: bám ngữ cảnh, ít bịa hơn
            "num_ctx": 4096,  # đủ cho 5 đoạn 800 ký tự cộng câu trả lời
            "num_predict": max_tokens,  # giới hạn độ dài trả lời, để câu hỏi không chiếm máy quá lâu
        },
    }
    try:
        # Kết nối phải nhanh; sinh chữ trên CPU thì có thể rất lâu
        timeout = httpx.Timeout(settings.llm_timeout, connect=5)
        # trust_env=False: không đi qua proxy của hệ thống, vì Ollama chạy ngay trên máy này
        with httpx.Client(timeout=timeout, trust_env=False) as client:
            response = client.post(f"{settings.ollama_url}/api/chat", json=body)
        if response.status_code == 404:
            raise LlmUnavailable(f"Chưa tải mô hình ngôn ngữ, hãy chạy: ollama pull {settings.llm_model}")
        response.raise_for_status()
        return json.loads(response.json()["message"]["content"])
    except httpx.ReadTimeout as exc:
        raise LlmUnavailable("Trợ lý trả lời quá lâu, bạn thử lại sau") from exc
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        raise LlmUnavailable("Trợ lý tạm thời không hoạt động, bạn thử lại sau") from exc
