# Bảng việc — Nhóm 3

Trạng thái: `todo` → `doing` → `review` → `done`. Chỉ nhóm trưởng (cùng Claude Code review) đổi sang `done` và merge.
Mã `M-xx`: thành viên tự làm (phần được chấm). Mã `AG-xx`: giao cho Antigravity.

## Mốc
| Mốc | Tuần | Cần có |
|---|---|---|
| 1 | 2 | Đặc tả, thiết kế dữ liệu, sơ đồ mô-đun, phân công (`docs/DAC_TA_TUAN2.md`) |
| 2 | 5 | Chức năng 1–4 chạy được (học liệu, tải lên/OCR, tìm kiếm, RAG) — demo 10 phút |
| 3 | 8 | Đủ chức năng bắt buộc, dữ liệu thử nghiệm, kết quả kiểm thử |
| 4 | 10 | Sản phẩm cuối, báo cáo 35–45 trang, slide |

---

## Việc của thành viên (giai đoạn tuần 1–5)

### M-01 · Khoa · Đăng nhập JWT + phân quyền — `todo`
`auth/`: băm mật khẩu, `/auth/login`, `/auth/me`, dependency `current_user`, `require_role()`.

### M-02 · Khoa · CRUD học phần/chương/tài liệu, tải lên, phiên bản, quyền xem/tải — `todo`
Kèm hàm `allowed_version_ids(user) -> set[int]` cho search và rag dùng.

### M-03 · Hải · `vn_text.py` (normalize, remove_accents, tokenize) — `todo`
Xong khi `pytest tests/test_vn_text.py` xanh. **Làm đầu tiên — Hưng và Đức Anh phụ thuộc.**

### M-04 · Hải · `extract.py` PDF/DOCX/PPTX + OCR tiếng Việt, tác vụ nền cập nhật `status` — `todo`

### M-05 · Hưng · `bm25.py`: chỉ mục ngược, BM25, không dấu, snippet, lưu/đọc đĩa — `todo`
Xong khi `pytest tests/test_bm25.py` xanh và `/api/search` trả kết quả thật.

### M-06 · Đức Anh · `chunking.py`, `embedding.py`, `vector_store.py` — `todo`

### M-07 · Đức Anh · `llm.py` (Ollama), `pipeline.py`, `/api/ask`, lưu QaLog — `todo`

---

## Việc của Antigravity

### AG-01 · Khung giao diện, lớp gọi API, dữ liệu giả, trang đăng nhập — `todo`
- **Được sửa:** `frontend/**`
- **Làm:**
  - `frontend/src/api.js`: hàm `login, me, listCourses, listDocuments, uploadDocument, search, ask, listQaLogs, flagQaLog, stats*`, đúng `docs/API_CONTRACT.md`; cờ `USE_MOCK = true` lấy dữ liệu từ `src/mocks/`; lưu token vào `localStorage`, gắn header `Authorization`.
  - `src/mocks/`: dữ liệu giả hợp lệ theo contract (3 học phần, 8 tài liệu, tên người giả).
  - Bố cục chung (thanh điều hướng, ẩn mục theo vai trò), trang `/login`, CSS gọn gàng, đáp ứng điện thoại.
- **Kiểm tra:** `npm install && npm run build` không lỗi; `npm run dev` mở được mọi trang.

### AG-02 · Trang Thư viện học liệu — `todo` (sau AG-01)
- **Được sửa:** `frontend/src/pages/Library*.jsx`, `frontend/src/components/**`, `frontend/src/mocks/**`
- **Làm:** cây học phần → chương bên trái; danh sách tài liệu (tiêu đề, tác giả, loại, phiên bản, trạng thái xử lý); lọc; trang chi tiết có lịch sử phiên bản, nút tải; form tải lên (giảng viên) gồm tệp PDF/DOCX/PPTX, học phần, chương, tác giả, loại, căn cứ được phép sử dụng.
- **Kiểm tra:** `npm run build`; thao tác được với mock.

### AG-03 · Trang Tìm kiếm — `todo` (sau AG-01)
- **Được sửa:** `frontend/src/pages/Search*.jsx`, `frontend/src/components/**`
- **Làm:** ô tìm kiếm, lọc theo học phần; kết quả hiện tiêu đề, số trang, điểm, snippet (render `<mark>` an toàn — chỉ cho phép thẻ `mark`).

### AG-04 · Trang Hỏi trợ lý — `todo` (sau AG-01)
- **Được sửa:** `frontend/src/pages/Ask*.jsx`, `frontend/src/components/**`
- **Làm:** giao diện chat; câu trả lời hiện số nguồn `[1]` bấm được → khung trích dẫn (tài liệu, trang, đoạn gốc); khi `found=false` hiện kiểu thông báo khác; trạng thái đang trả lời.

### AG-05 · Script dữ liệu giả — `todo`
- **Được sửa:** `backend/scripts/seed.py`, `backend/data/seed/**`
- **Làm:** tạo bảng (`Base.metadata.create_all`) và chèn người dùng giả (1 admin, 3 giảng viên, 20 học viên, mật khẩu ghi trong `backend/data/seed/README.md`), 3 lớp, 3 học phần kèm chương. Chạy lại không bị nhân đôi.
- **Kiểm tra:** `python scripts/seed.py` chạy 2 lần liên tiếp không lỗi.

### AG-06 · Trang Xem lại câu hỏi (giảng viên) + Thống kê — `todo` (sau AG-01)
- **Được sửa:** `frontend/src/pages/Review*.jsx`, `frontend/src/pages/Stats*.jsx`, `frontend/src/components/**`
- **Làm:** bảng QaLog lọc theo học phần/đã đánh dấu, nút đánh dấu sai + ghi chú + câu trả lời đúng; trang thống kê với biểu đồ lượt truy cập theo ngày, top tài liệu, top chủ đề (được thêm thư viện `recharts`).
