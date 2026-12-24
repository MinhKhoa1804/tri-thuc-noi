"""Gọi mô hình ngôn ngữ: Ollama cục bộ (mặc định, được cộng điểm) hoặc API ngoài.

Phụ trách: Nguyễn Đức Anh.
"""

from __future__ import annotations

SYSTEM_PROMPT = (
    "Bạn là trợ lý học tập. Chỉ trả lời dựa trên các đoạn NGỮ CẢNH được đánh số. "
    "Sau mỗi ý, ghi số nguồn trong ngoặc vuông, ví dụ [1]. "
    "Nếu ngữ cảnh không đủ thông tin, trả lời đúng một câu: "
    "'Học liệu hiện có không chứa thông tin để trả lời câu hỏi này.'"
)


def generate(system: str, user: str) -> str:
    """Gửi prompt tới LLM theo settings.llm_provider, trả về văn bản."""
    raise NotImplementedError("Đức Anh: tự cài đặt (httpx -> Ollama /api/chat)")
