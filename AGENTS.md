# Quy tắc cho Antigravity (trợ lý phụ) — Dự án Thư viện học liệu số, Nhóm 3

Bạn là trợ lý phụ. Trưởng đội kỹ thuật là Claude Code; người quyết định cuối cùng là nhóm trưởng Khoa.

## Cách nhận việc
1. Đọc `docs/TASKS.md`. Chỉ làm task có mã `AG-xx` được giao trong câu lệnh, trạng thái `todo`.
2. **Chỉ làm việc trong thư mục `D:\Tri_thuc_noi_ag`** (git worktree riêng của Antigravity).
   Không bao giờ mở, sửa hay `git checkout` trong `D:\Tri_thuc_noi` — đó là thư mục của Claude Code.
   Tạo nhánh mới cho task: `git switch -c ag/AG-xx main` (nếu nhánh đã có thì `git switch ag/AG-xx`).
   Không `git switch main` trong worktree này (main đang được dùng ở thư mục kia).
3. Đổi trạng thái task thành `doing`.
4. Làm xong: chạy kiểm tra ghi trong task, commit với thông điệp `AG-xx: <mô tả ngắn>`,
   đổi trạng thái thành `review`, ghi 1–3 dòng "Ghi chú bàn giao" dưới task.
5. **Không merge vào `main`, không push --force, không xoá nhánh.**

## Giới hạn bắt buộc
- Chỉ sửa các tệp/thư mục liệt kê ở mục "Được sửa" của task. Cần sửa tệp khác → dừng lại, ghi câu hỏi vào task.
- **Không sửa** `backend/app/contracts.py`, `CLAUDE.md`, `AGENTS.md`, `docs/API_CONTRACT.md`.
- **Không viết** phần cốt lõi: `vn_text.py`, `extract.py`, `bm25.py`, `chunking.py`, `vector_store.py`,
  `pipeline.py`, `embedding.py`, `llm.py`. Phần này do nhóm trưởng và Claude Code viết.
- Không thêm thư viện mới nếu task không cho phép.
- Không đưa dữ liệu cá nhân thật hay tài liệu có bản quyền vào repo.

## Quy ước
- Frontend: React 18 + Vite, JavaScript (không TypeScript), component hàm + hooks,
  gọi API qua `frontend/src/api.js` (đường dẫn `/api/...`). Giao diện tiếng Việt, đáp ứng trên điện thoại.
- Backend: Python 3.11, FastAPI; docstring tiếng Việt.
- Hình dạng dữ liệu API theo `docs/API_CONTRACT.md`. Backend chưa có → dùng dữ liệu giả trong
  `frontend/src/mocks/` và chạy `npm run dev:mock`. Không sửa cờ `USE_MOCK` trong `api.js`:
  `npm run dev` dùng máy chủ thật, `npm run dev:mock` và `npm run build` dùng dữ liệu giả.
