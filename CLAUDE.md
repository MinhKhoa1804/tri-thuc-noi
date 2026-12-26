# Tri Thức Nội — Thư viện học liệu số & Trợ lý hỏi đáp — Nhóm 3, BTL Kỹ thuật lập trình

Nhận diện thương hiệu (logo, bảng màu): `docs/brand/README.md`.
Tình trạng hiện tại và cách làm việc đã thống nhất với Khoa: `docs/BAN_GIAO.md` (đọc trước khi bắt đầu phiên mới).

## Nhóm
Khoa cùng Claude Code đã làm các chức năng chính, dữ liệu thử nghiệm, báo cáo và slide. Từ 2026-12-26, các thành viên khác cũng nhận việc và tự làm trên nhánh `feat/<tên>-<việc>`; **ai làm việc nào xem bảng ở đầu `docs/TASKS.md`**. Không làm thay mục đã giao cho người khác, trừ khi Khoa bảo. Ngoài ra mỗi thành viên phụ trách *trình bày* một mô-đun khi bảo vệ:

| Thành viên | Mô-đun trình bày khi bảo vệ | Thư mục |
|---|---|---|
| Nguyễn Lê Minh Khoa (nhóm trưởng) | auth, library, analytics, triển khai | `backend/app/modules/{auth,library,analytics}` |
| Ngô Đức Hải | ingest: trích xuất, OCR, xử lý tiếng Việt | `backend/app/modules/ingest` |
| Trần Vũ Hưng | search: chỉ mục ngược, BM25 | `backend/app/modules/search` |
| Nguyễn Đức Anh | rag: chunking, embedding, vector, LLM; study: ôn tập | `backend/app/modules/{rag,study}` |

## Vai trò AI
- **Claude Code (trưởng đội kỹ thuật):** kiến trúc, `contracts.py`, viết phần cốt lõi cùng Khoa, review.
- **Antigravity (hỗ trợ):** giao diện React, CRUD đơn giản, dữ liệu mẫu, test theo mẫu. Quy tắc riêng ở `AGENTS.md`.
- Điều phối qua `docs/TASKS.md`. Task của Antigravity có mã `AG-xx`, làm trên nhánh `ag/AG-xx`.
- Git: tên `Group_3_B5D15` (cấu hình riêng cho repo này).

## Quy định đề bài ảnh hưởng tới cách làm
- Phần cốt lõi phải giải thích được khi vấn đáp: `vn_text.py`, `bm25.py`, `chunking.py`, `vector_store.py`, `pipeline.py`. Không dùng thư viện BM25/vector DB có sẵn. Viết mã dễ đọc, chú thích kỹ từng bước thuật toán, kèm độ phức tạp, để thành viên trình bày mô-đun đó học lại được.
- Mỗi mô-đun cốt lõi có một tệp giải thích `docs/giai_thich/<mô-đun>.md` (ý tưởng, cấu trúc dữ liệu, độ phức tạp, câu hỏi vấn đáp có thể gặp) cho người trình bày.
- Mọi công cụ AI đã dùng phải ghi vào `docs/AI_USAGE.md`.
- Chỉ dùng học liệu được phép/công khai; dữ liệu người dùng là giả lập.

## Kiến trúc
- Backend: Python 3.11+, FastAPI, SQLAlchemy 2, SQLite (dev) / PostgreSQL (triển khai).
- Frontend: React 18 + Vite, gọi `/api/*` (proxy sang cổng 8000).
- Mô-đun chỉ trao đổi dữ liệu qua `backend/app/contracts.py`; API mô tả ở `docs/API_CONTRACT.md`.

## Lệnh
```
powershell -ExecutionPolicy Bypass -File backend\scripts\cai_dat.ps1   # máy mới: cài hết và phục hồi dữ liệu
cd backend; py -V:3.12 -m venv .venv; .venv\Scripts\activate; pip install -r requirements.txt
# Dùng Python 3.12: underthesea chưa có wheel cho 3.15 (máy Khoa có cả hai, mặc định là 3.15)
uvicorn app.main:app --reload          # http://localhost:8000/docs
pytest
cd frontend; npm install; npm run dev  # http://localhost:5173, cần backend đang chạy
npm run dev:mock                       # giao diện với dữ liệu giả, không cần backend
```

## Quy ước
- Chú thích, docstring, thông báo lỗi bằng tiếng Việt; tên biến/hàm tiếng Anh.
- Endpoint chưa làm trả `not_implemented("<người phụ trách>")`.
- Nhánh: `main` (ổn định, chỉ merge sau review) · `feat/<tên>-<việc>` cho thành viên · `ag/AG-xx` cho Antigravity.
