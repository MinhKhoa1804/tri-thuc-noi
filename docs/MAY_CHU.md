# Cho người khác dùng qua Internet

Máy chủ chạy trên máy của Hưng. Tailscale Funnel tạo một đường link `https://<tên máy>.<tên mạng>.ts.net` và chuyển người truy cập về máy này. Người dùng chỉ cần trình duyệt, không phải cài gì. Không phải mở tường lửa hay chỉnh bộ phát Wi-Fi.

## Làm một lần
1. **Sao lưu dữ liệu**, nên lưu sang ổ khác. Chạy trong thư mục `backend`:
   ```powershell
   .venv\Scripts\python.exe scripts\backup.py
   ```
2. **Đổi mật khẩu mẫu.** Mật khẩu mẫu ghi trong mã nguồn nên ai cũng biết. Lệnh này đổi thành mật khẩu ngẫu nhiên và ghi ra một tệp trong `backend/data`:
   ```powershell
   .venv\Scripts\python.exe scripts\mat_khau_mau.py --doi
   ```
   Gửi riêng cho từng người, nhắc họ đổi lại, rồi xoá tệp. Sau bước này `scripts/evaluate.py` không đăng nhập được bằng mật khẩu mẫu nữa; muốn đánh giá thì chạy trên bản dữ liệu mẫu riêng.
3. **Cài Tailscale** từ https://tailscale.com/download, rồi tự đăng nhập. Gói miễn phí là đủ.

## Mỗi lần bật
Tắt máy chủ đang chạy ở cổng 8000, mở Ollama, rồi chạy trong thư mục dự án:
```powershell
powershell -ExecutionPolicy Bypass -File backend\scripts\chay_may_chu.ps1 -Internet
```
Lần đầu, Tailscale có thể hiện một đường link để bật Funnel: mở link đó và đồng ý. Đường link cho người dùng hiện ngay trong cửa sổ. Bỏ `-Internet` thì chỉ mở trên máy này, để xem thử.

Lệnh từ chối mở ra Internet nếu còn tài khoản dùng mật khẩu mẫu hoặc chưa có `JWT_SECRET`.

**Tắt:** nhấn Ctrl+C, đường link đóng theo. Nếu đóng ngang cửa sổ thì chạy thêm `tailscale funnel --https=443 off`.

## Cài như ứng dụng
Mở link bằng trình duyệt, không mở trong Zalo hay Messenger.
- **Android, máy tính (Chrome, Edge):** đăng nhập, bấm ảnh đại diện, chọn **Cài ứng dụng**.
- **iPhone, iPad:** mở bằng Safari, bấm nút Chia sẻ, chọn **Thêm vào Màn hình chính**.

Ứng dụng vẫn lấy dữ liệu từ máy chủ, nên máy chủ tắt thì không dùng được. Khi có bản mới, ứng dụng tự dùng bản mới, không phải cài lại.

## Cần nhớ
- Máy tắt, ngủ hoặc mất mạng thì không ai vào được. Nên cắm sạc và không gập máy.
- Ai có link cũng thấy trang đăng nhập; tài khoản do quản trị viên cấp, không có tự đăng ký.
- Một tên đăng nhập gõ sai 10 lần trong 15 phút thì phải chờ. Người đang đăng nhập không bị ảnh hưởng. Khởi động lại máy chủ là đếm lại.
- Tailscale giới hạn băng thông của Funnel và không công bố con số, nên tải tệp lớn có thể chậm.
- Trợ lý chạy trên máy này, nhiều người hỏi cùng lúc thì phải chờ lâu hơn.
- Sao lưu đều đặn; cách phục hồi xem `docs/giai_thich/sao_luu.md`.
