<img src="docs/brand/logo.webp" alt="Tri Thức Nội" width="120" />

# Tri Thức Nội — Thư viện học liệu số & Trợ lý hỏi đáp học tập

Bài tập lớn môn Kỹ thuật lập trình — Nhóm 3.

## Yêu cầu
- Python 3.12 (3.11–3.13 đều được; 3.14+ chưa cài được `underthesea`)
- Node.js 20+
- Tesseract OCR có gói ngôn ngữ `vie` (cài bằng `backend\scripts\setup_ocr.ps1`, xem bên dưới)
- Ollama (để chạy LLM cục bộ; cài bằng `winget install Ollama.Ollama`)

## Cài trên máy Windows mới
```powershell
powershell -ExecutionPolicy Bypass -File backend\scripts\cai_dat.ps1
```
Tập lệnh tự cài mọi thứ ở trên và mọi bước dưới đây; chi tiết ở `docs/BAN_GIAO.md`. Muốn làm từng bước thì theo phần sau.

## Chạy khi phát triển
```powershell
cd backend
py -V:3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy ..\.env.example .env
powershell -ExecutionPolicy Bypass -File scripts\setup_ocr.ps1
.venv\Scripts\python.exe scripts\setup_embedding.py   # tải mô hình nhúng, khoảng 490 MB
ollama pull qwen2.5:3b                               # tải mô hình ngôn ngữ, khoảng 1,9 GB
.venv\Scripts\python.exe scripts\seed.py              # tạo tài khoản giả, mật khẩu ở backend/data/seed/README.md
uvicorn app.main:app --reload
```
API ở http://localhost:8000/docs.

```powershell
cd frontend
npm install
npm run dev
```
Giao diện ở http://localhost:5173, dùng dữ liệu thật từ máy chủ nên phải bật backend trước. Muốn xem giao diện mà không cần máy chủ thì chạy `npm run dev:mock` (dữ liệu giả).

## Sao lưu và phục hồi
Chạy trong thư mục `backend`. Sao lưu được cả khi máy chủ đang chạy; phục hồi thì phải tắt máy chủ trước.
```powershell
.venv\Scripts\python.exe scripts\backup.py --out E:\sao_luu
.venv\Scripts\python.exe scripts\restore.py E:\sao_luu\<tên tệp>.zip
```
Bỏ `--out` thì lưu vào `backend\data\backups`. Tệp sao lưu chứa toàn bộ dữ liệu và không mã hoá, hãy cất nơi an toàn. Tệp `.env` không nằm trong bản sao lưu. Chi tiết: `docs/giai_thich/sao_luu.md`.

## Tài liệu
- `docs/DAC_TA_TUAN2.md`: đặc tả và thiết kế
- `docs/API_CONTRACT.md`: hợp đồng API
- `docs/TASKS.md`: bảng việc
- `docs/HUONG_DAN_ANTIGRAVITY.md`: phối hợp với Antigravity
- `docs/AI_USAGE.md`: ghi nhận sử dụng AI
- `docs/bao_cao/`: báo cáo · `docs/slide/`: slide bảo vệ

## Cho người khác dùng qua Internet
Xem `docs/MAY_CHU.md`.

## Bản demo giao diện trên Render
`render.yaml` khai báo một Static Site chỉ gồm giao diện với dữ liệu giả. Không có backend: tải lên, tìm kiếm và hỏi đáp trên đó chỉ là mô phỏng. Bản đầy đủ chạy trên máy theo hướng dẫn ở trên; `npm run build:real` tạo bản giao diện dùng máy chủ thật.
