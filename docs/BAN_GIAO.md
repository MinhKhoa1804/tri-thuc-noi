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

**Đã xong:** mọi chức năng của đề (M-01 đến M-15), báo cáo, slide, 295 kiểm thử đều đạt. Dữ liệu có 24 tài khoản giả lập và 19 tài liệu, trong đó 18 học liệu mẫu.

**Đang chờ:** các góp ý G-01 đến G-06 trong `docs/TASKS.md`, trừ G-05 đã làm; G-05 và G-07 (menu tài khoản, sáng/tối, hồ sơ) chờ xem lại. Khoa báo mục nào thì làm mục đó; nên làm G-02 (vai trò) trước vì G-06 phụ thuộc vào nó.

**Cách làm việc Khoa đã thống nhất:**
- Trả lời bằng tiếng Việt, tránh thuật ngữ, lệnh nào cần chạy thì đưa nguyên lệnh.
- Chỉ có Khoa và Claude Code làm; không giao việc cho ba thành viên còn lại.
- Commit trên máy sau mỗi việc; chỉ đẩy lên GitHub hoặc gộp nhánh `ag/*` khi Khoa bảo.
- Dữ liệu trong `backend/data` là dữ liệu thật của Khoa: thử nghiệm thì dùng CSDL tạm và cổng khác 8000, 5173.
- CSDL tạo bằng `create_all`, chưa có công cụ nâng cấp: thêm bảng thì được, thêm cột vào bảng cũ thì phải viết bước chuyển đổi.
- Cài phần mềm cần cho dự án thì được, nói rõ đã cài gì.

**Việc của Khoa:** hỏi giảng viên về quy định commit của từng thành viên và số trang báo cáo; điền trang bìa, bảng đóng góp (chương 12), cột cuối `docs/AI_USAGE.md`, slide 1; đọc lại điểm trong `backend/data/seed/ket_qua_*.csv`.
