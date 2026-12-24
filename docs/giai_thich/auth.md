# Giải thích mô-đun đăng nhập và phân quyền (`auth`)

Người trình bày: Nguyễn Lê Minh Khoa. Mã nguồn: `backend/app/core/security.py`, `backend/app/modules/auth/`.

## 1. Luồng hoạt động
1. Người dùng gửi tên đăng nhập và mật khẩu tới `POST /api/auth/login`.
2. Server băm mật khẩu bằng bcrypt và so với bản băm trong CSDL.
3. Đúng thì server trả về **JWT**, là chuỗi có chữ ký chứa id, vai trò và hạn dùng.
4. Các lần gọi sau, trình duyệt gửi `Authorization: Bearer <token>`.
5. `get_current_user` kiểm tra chữ ký và hạn, rồi đọc người dùng từ CSDL. `require_role` kiểm tra vai trò.

## 2. Các quyết định thiết kế
| Quyết định | Lý do |
|---|---|
| bcrypt có muối | Hai người cùng mật khẩu vẫn có bản băm khác nhau; thuật toán cố ý chậm để chống dò |
| Đọc lại người dùng từ CSDL ở mỗi request | Đổi vai trò hoặc xoá tài khoản có hiệu lực ngay, không phải chờ token hết hạn |
| Cùng một thông báo khi sai tên hoặc sai mật khẩu | Không để lộ tài khoản nào có thật |
| Vẫn băm khi tài khoản không tồn tại | Thời gian phản hồi như nhau, tránh dò tài khoản theo thời gian |
| Token mang dấu vết của mật khẩu (`password_stamp`) | Đổi mật khẩu hoặc khoá tài khoản thì mọi phiên cũ hết hiệu lực ngay |
| Khoá thay vì xoá tài khoản đã có hoạt động | Nhật ký và tài liệu không bị mất chủ |
| Quản trị viên không tự khoá, xoá, hạ quyền mình | Hệ thống luôn còn ít nhất một quản trị viên |
| `JWT_SECRET` lấy từ `.env`, thiếu thì sinh ngẫu nhiên | Không để khoá bí mật trong mã nguồn |

## 3. Quản trị tài khoản và lớp
Mã nguồn: `auth/admin.py`, chỉ quản trị viên gọi được. Trang **Quản trị** có ba mục: người dùng, lớp, học phần. Mọi người tự đổi mật khẩu ở trang **Đổi mật khẩu**.

- **Khoá tài khoản:** bản băm mật khẩu được thay bằng `"!"`. Không mật khẩu nào băm ra chuỗi này nên không đăng nhập được. Nhờ vậy không cần thêm cột vào CSDL đang dùng. Muốn mở khoá thì đặt mật khẩu mới.
- **Xoá tài khoản:** khoá ngoại trong CSDL chặn việc xoá người đã có tài liệu hoặc nhật ký.
- **Giảng viên đang có tài liệu** không chuyển thành học viên được, vì người tải lên luôn quản lý được tài liệu của mình.
- **Xoá lớp** chỉ gỡ thành viên khỏi lớp. Lớp đang được cấp quyền xem tài liệu thì phải gỡ quyền trước.

## 4. Câu hỏi vấn đáp có thể gặp
1. **401 khác 403 thế nào?** 401 là chưa đăng nhập hoặc token hỏng; 403 là đã đăng nhập nhưng không đủ quyền.
2. **Sửa vai trò trong token được không?** Không. Sửa nội dung thì chữ ký sai. Hơn nữa server lấy vai trò từ CSDL, không lấy từ token.
3. **JWT có được mã hoá không?** Không, chỉ được ký. Ai có token cũng đọc được nội dung, nên không đặt thông tin mật vào đó.
4. **Vì sao mật khẩu tối đa 72 byte?** Đó là giới hạn của bcrypt.
5. **Hạn chế?** Chưa giới hạn số lần đăng nhập sai và chưa thu hồi được riêng một token (chỉ thu hồi được tất cả phiên của một người, bằng cách đổi mật khẩu). Thêm người dùng phải làm từng người một, chưa nhập được từ tệp Excel.
6. **Dấu vết mật khẩu trong token có làm lộ mật khẩu không?** Không. Đó là 16 ký tự đầu của SHA-256 tính trên bản băm bcrypt có muối, không suy ngược ra mật khẩu được.
7. **Vì sao nhập sai mật khẩu hiện tại lại trả 422 chứ không phải 401?** Phiên đăng nhập vẫn hợp lệ. Trả 401 thì giao diện hiểu là hết phiên và đẩy người dùng ra trang đăng nhập.
