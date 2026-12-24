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

## Học liệu mẫu (18 tệp)

Thư mục `hoc_lieu/` chứa học liệu công khai của ba học phần. `hoc_lieu/danh_sach.csv` ghi tên, tác giả, nguồn, giấy phép và phần đã chỉnh sửa của từng tệp.

- 17 tệp lấy từ Wikipedia tiếng Việt (CC BY-SA 4.0). Nhóm chuyển một số bài sang DOCX, PPTX và bản scan để thử đủ định dạng.
- 1 tệp là sách *Hướng dẫn lập trình C* của Beej, bản tiếng Việt (CC BY-NC-ND 3.0): giữ nguyên bản gốc, không dùng thương mại.

Nạp vào hệ thống (đã chạy `seed.py`, máy chủ đang chạy):

```powershell
.venv\Scripts\python.exe scripts\load_samples.py
```

Tập lệnh tải tệp lên qua API như giảng viên thật, mở quyền xem và tải cho mọi giảng viên, học viên, rồi chờ xử lý xong (khoảng 5–8 phút, lâu nhất là sách 322 trang). Tài liệu đã có tên trùng thì bỏ qua, nên chạy lại không sinh bản trùng.

## Bộ đo chất lượng

| Tệp | Nội dung |
|---|---|
| `truy_van.csv` | 30 truy vấn tìm kiếm (15 có dấu, 15 không dấu) kèm trang đúng |
| `cau_hoi.csv` | 50 câu hỏi kèm đáp án, từ khoá bắt buộc và trang nguồn; 5 câu cuối học liệu không trả lời được |
| `cau_hoi_kiem_tra.csv` | 20 câu khác, chưa dùng để chỉnh trợ lý |
| `ket_qua_lan_1.csv` đến `ket_qua_lan_3.csv` | Câu trả lời của 50 câu ở ba lần đo, có điểm máy chấm và điểm chấm tay |
| `ket_qua_kiem_tra.csv` | Câu trả lời của 20 câu kiểm tra |

```powershell
.venv\Scripts\python.exe scripts\evaluate.py search    # vài giây
.venv\Scripts\python.exe scripts\evaluate.py ask       # 35-60 phút, ghi vào ket_qua_tro_ly.csv
.venv\Scripts\python.exe scripts\evaluate.py report    # tính lại sau khi sửa cột `dung` bằng tay
```

Câu hỏi và đáp án do Claude Code soạn từ chính học liệu và chốt trước khi chạy thử; nhóm cần đọc lại.
