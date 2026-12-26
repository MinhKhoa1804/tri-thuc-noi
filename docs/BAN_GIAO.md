# Bàn giao sang máy mới

Từ 2026-12-26 dự án chuyển hẳn sang máy mới của Khoa. Máy cũ (Dell Latitude 7480) chỉ còn là bản lưu.

## Cài trên máy mới

1. Giải nén gói `Tri_thuc_noi_chuyen_may.zip` vào một đường dẫn ngắn, ví dụ `D:\` (hoặc `C:\`), được thư mục `Tri_thuc_noi`. Không đặt trong OneDrive.
2. Mở PowerShell trong thư mục đó và chạy:

```powershell
powershell -ExecutionPolicy Bypass -File backend\scripts\cai_dat.ps1
```

Tập lệnh tự cài Git, Node.js, Python 3.12, Tesseract, Ollama, tải hai mô hình AI và phục hồi dữ liệu. Tổng cộng tải khoảng 4 GB. Bị ngắt giữa chừng thì chạy lại, bước đã xong được bỏ qua. Khi Windows hỏi quyền cài đặt thì bấm Yes.

- **Python 3.12, không dùng bản mới nhất:** `underthesea` (tách từ tiếng Việt) chưa có bản cài sẵn cho Python quá mới. Máy có sẵn bản khác cũng không sao, hai bản cài song song được.
- **`requirements.lock.txt`** ghi đúng phiên bản thư viện đã qua kiểm thử. Thêm thư viện thì sửa `requirements.txt` rồi ghi lại tệp này bằng `pip freeze`.
- **Microsoft Office** phải tự cài. Không có thì tệp Word, PowerPoint tải lên mới chỉ hiện chữ.
- **Khoá bí mật `.env`** được sinh mới, không mang từ máy cũ.
- **GitHub:** lần `git push` đầu tiên sẽ mở trình duyệt để đăng nhập.

## Cho Claude Code ở phiên mới

Phiên trò chuyện cũ nằm lại ở máy cũ. Đọc `CLAUDE.md`, tệp này và `docs/TASKS.md` là đủ để làm tiếp.

**Đã xong:** mọi chức năng của đề (M-01 đến M-15), báo cáo, slide, 321 kiểm thử đều đạt. Dữ liệu có 24 tài khoản giả lập và 19 tài liệu, trong đó 18 học liệu mẫu.

**Đang chờ:** G-08 (Hưng) đã gộp, còn 3 lỗi nhỏ ở khung hướng dẫn. G-06 (Đức Anh) đã làm trên nhánh `feat/ducanh-thong-bao`, chờ xem lại và gộp. Phần còn lại của G-03, G-07 giao cho Hải. G-04 bỏ, không làm. G-01 (Hưng, xem `docs/MAY_CHU.md`), G-02 (Hưng), G-05 (Hưng, Đức Anh) và G-07 (Hưng) đã xong. Bảng ai làm việc nào ở đầu `docs/TASKS.md`.

**Cách làm việc Khoa đã thống nhất:**
- Trả lời bằng tiếng Việt, tránh thuật ngữ, lệnh nào cần chạy thì đưa nguyên lệnh.
- Cả nhóm cùng làm, việc của ai ghi ở đầu `docs/TASKS.md`. Không làm thay mục đã giao cho người khác, trừ khi Khoa bảo.
- Commit trên máy sau mỗi việc; chỉ đẩy lên GitHub hoặc gộp nhánh `ag/*` khi Khoa bảo.
- Dữ liệu trong `backend/data` là dữ liệu thật của Khoa: thử nghiệm thì dùng CSDL tạm và cổng khác 8000, 5173.
- CSDL tạo bằng `create_all`, chưa có công cụ nâng cấp: thêm bảng thì được, thêm cột vào bảng cũ thì phải viết bước chuyển đổi.
- Cài phần mềm cần cho dự án thì được, nói rõ đã cài gì.

**Việc của Khoa:** hỏi giảng viên về quy định commit của từng thành viên và số trang báo cáo; điền trang bìa, bảng đóng góp (chương 12), cột cuối `docs/AI_USAGE.md`, slide 1; đọc lại điểm trong `backend/data/seed/ket_qua_*.csv`.
