# Dữ liệu giả lập (seed)

> **Lưu ý:** Toàn bộ tài khoản, họ tên, lớp học và học phần do `scripts/seed.py` tạo đều là **dữ liệu giả lập** phục vụ phát triển và kiểm thử cục bộ. Không dùng các mật khẩu mặc định này trong môi trường triển khai thật.

## Cách chạy

Trong thư mục `backend/`:

```powershell
.venv\Scripts\python.exe scripts\seed.py
```

Tập lệnh dùng sẵn `create_tables` và `hash_password` (bcrypt), chạy lặp lại nhiều lần không làm nhân đôi bản ghi.

## Tài khoản giả lập (24 người dùng)

| Vai trò | Tên đăng nhập | Số lượng | Mật khẩu | Phân lớp |
|---|---|---|---|---|
| `admin` | `admin` | 1 | `Admin@123` | `KTLT-01`, `CTDL-01`, `CSDL-01` |
| `lecturer` | `gv01` | 1 | `Gv@123` | `KTLT-01` |
| `lecturer` | `gv02` | 1 | `Gv@123` | `CTDL-01` |
| `lecturer` | `gv03` | 1 | `Gv@123` | `CSDL-01` |
| `student` | `hv01` – `hv07` | 7 | `Hv@123` | `KTLT-01` |
| `student` | `hv08` – `hv14` | 7 | `Hv@123` | `CTDL-01` |
| `student` | `hv15` – `hv20` | 6 | `Hv@123` | `CSDL-01` |

## Lớp học và học phần

- **3 lớp học:** `KTLT-01`, `CTDL-01`, `CSDL-01`.
- **3 học phần (10 chương):**
  - `KTLT` — Kỹ thuật lập trình (4 chương)
  - `CTDL` — Cấu trúc dữ liệu và giải thuật (3 chương)
  - `CSDL` — Cơ sở dữ liệu (3 chương)
