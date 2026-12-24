# Thư viện học liệu số & Trợ lý hỏi đáp — Nhóm 3, BTL Kỹ thuật lập trình

## Nhóm
| Thành viên | Mô-đun | Thư mục |
|---|---|---|
| Nguyễn Lê Minh Khoa (nhóm trưởng) | auth, library, analytics, triển khai | `backend/app/modules/{auth,library,analytics}` |
| Ngô Đức Hải | ingest: trích xuất, OCR, xử lý tiếng Việt | `backend/app/modules/ingest` |
| Trần Vũ Hưng | search: chỉ mục ngược, BM25 | `backend/app/modules/search` |
| Nguyễn Đức Anh | rag: chunking, embedding, vector, LLM | `backend/app/modules/rag` |

## Vai trò AI
- **Claude Code (trưởng đội kỹ thuật):** kiến trúc, `contracts.py`, review, hỗ trợ thành viên hiểu và viết phần cốt lõi.
- **Antigravity (hỗ trợ):** giao diện React, CRUD đơn giản, dữ liệu mẫu, test theo mẫu. Quy tắc riêng ở `AGENTS.md`.
- Điều phối qua `docs/TASKS.md`. Task của Antigravity có mã `AG-xx`, làm trên nhánh `ag/AG-xx`.

## Quy định đề bài ảnh hưởng tới cách làm
- Phần cốt lõi do nhóm tự viết và giải thích được: `vn_text.py`, `bm25.py`, `chunking.py`, `vector_store.py`, `pipeline.py`. AI chỉ gợi ý, giải thích, review; **thành viên phụ trách tự viết và tự commit**. Không dùng thư viện BM25/vector DB có sẵn.
- Commit Git là căn cứ chấm đóng góp: mỗi thành viên commit bằng tài khoản Git của mình.
- Mọi công cụ AI đã dùng phải ghi vào `docs/AI_USAGE.md`.
- Chỉ dùng học liệu được phép/công khai; dữ liệu người dùng là giả lập.

## Kiến trúc
- Backend: Python 3.11+, FastAPI, SQLAlchemy 2, SQLite (dev) / PostgreSQL (triển khai).
- Frontend: React 18 + Vite, gọi `/api/*` (proxy sang cổng 8000).
- Mô-đun chỉ trao đổi dữ liệu qua `backend/app/contracts.py`; API mô tả ở `docs/API_CONTRACT.md`.

## Lệnh
```
cd backend; python -m venv .venv; .venv\Scripts\activate; pip install -r requirements.txt
uvicorn app.main:app --reload          # http://localhost:8000/docs
pytest
cd frontend; npm install; npm run dev  # http://localhost:5173
```

## Quy ước
- Chú thích, docstring, thông báo lỗi bằng tiếng Việt; tên biến/hàm tiếng Anh.
- Endpoint chưa làm trả `not_implemented("<người phụ trách>")`.
- Nhánh: `main` (ổn định, chỉ merge sau review) · `feat/<tên>-<việc>` cho thành viên · `ag/AG-xx` cho Antigravity.
