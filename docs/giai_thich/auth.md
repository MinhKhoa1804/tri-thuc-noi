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
| `JWT_SECRET` lấy từ `.env`, thiếu thì sinh ngẫu nhiên | Không để khoá bí mật trong mã nguồn |

## 3. Câu hỏi vấn đáp có thể gặp
1. **401 khác 403 thế nào?** 401 là chưa đăng nhập hoặc token hỏng; 403 là đã đăng nhập nhưng không đủ quyền.
2. **Sửa vai trò trong token được không?** Không. Sửa nội dung thì chữ ký sai. Hơn nữa server lấy vai trò từ CSDL, không lấy từ token.
3. **JWT có được mã hoá không?** Không, chỉ được ký. Ai có token cũng đọc được nội dung, nên không đặt thông tin mật vào đó.
4. **Vì sao mật khẩu tối đa 72 byte?** Đó là giới hạn của bcrypt.
5. **Hạn chế?** Chưa giới hạn số lần đăng nhập sai và chưa thu hồi được từng token trước hạn.
