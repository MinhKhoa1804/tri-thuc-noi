"""Quy trình RAG: câu hỏi -> truy hồi -> sinh câu trả lời có dẫn nguồn.

Phụ trách: Nguyễn Đức Anh.

Các bước:
1. Nhúng câu hỏi (embedding.py) và lấy top-k chunk từ VectorStore.
2. (Khuyến khích) Kết hợp điểm BM25 của mô-đun search — "hybrid retrieval".
3. Nếu điểm tốt nhất < settings.rag_min_score -> Answer(found=False) với câu
   "Học liệu hiện có không chứa thông tin để trả lời câu hỏi này." — KHÔNG gọi LLM.
4. Ngược lại dựng prompt (llm.py) yêu cầu chỉ trả lời từ ngữ cảnh, đánh số
   nguồn [1], [2]...; gọi LLM; ánh xạ [n] trong câu trả lời sang Citation.
5. Ghi QaLog (câu hỏi, câu trả lời, nguồn) để giảng viên xem lại.
"""

from __future__ import annotations

from app.contracts import Answer


def answer(question: str, allowed_versions: set[int] | None = None) -> Answer:
    raise NotImplementedError("Đức Anh: tự cài đặt")
