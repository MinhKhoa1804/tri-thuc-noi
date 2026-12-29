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
| Không ai tự khoá, xoá, đổi vai trò của mình | Hệ thống luôn còn đúng một quản trị viên tối cao |
| `JWT_SECRET` lấy từ `.env`, thiếu thì sinh ngẫu nhiên | Không để khoá bí mật trong mã nguồn |

## 3. Quản trị tài khoản và lớp
Mã nguồn: `auth/admin.py`, chỉ quản trị viên gọi được. Trang **Quản trị** có ba mục: người dùng, lớp, học phần. Mọi người tự đổi mật khẩu ở trang **Đổi mật khẩu**, mở từ ảnh đại diện ở góc phải.

- **Khoá tài khoản:** bản băm mật khẩu được thay bằng `"!"`. Không mật khẩu nào băm ra chuỗi này nên không đăng nhập được. Nhờ vậy không cần thêm cột vào CSDL đang dùng. Muốn mở khoá thì đặt mật khẩu mới.
- **Xoá tài khoản:** khoá ngoại trong CSDL chặn việc xoá người đã có tài liệu hoặc nhật ký.
- **Giảng viên đang có tài liệu** không chuyển thành học viên được, vì người tải lên luôn quản lý được tài liệu của mình.
- **Xoá lớp** chỉ gỡ thành viên khỏi lớp. Lớp đang được cấp quyền xem tài liệu thì phải gỡ quyền trước.

### Bốn vai trò
| Việc | Tối cao (`admin`) | Đồng quản trị (`co_admin`) |
|---|---|---|
| Quản lý giảng viên, học viên, lớp, học phần, tài liệu; xem thống kê, nhật ký | Có | Có |
| Thêm, sửa, khoá, xoá, đổi vai trò, đặt lại mật khẩu của quản trị viên khác | Có | Không |
| Chuyển quyền tối cao | Có, nhập lại mật khẩu | Không |

- `User.is_admin` đúng với cả hai loại. Các mô-đun khác chỉ hỏi thuộc tính này; khác biệt giữa hai loại nằm gọn trong `_check_target` và `_check_new_role` của `auth/admin.py`.
- **Chuyển quyền** là hai lệnh `UPDATE ... WHERE role = ...` trong một giao dịch: hạ quyền người chuyển, nâng quyền người nhận. Lệnh nào không khớp đúng một dòng thì huỷ cả hai. Nhờ vậy, hai yêu cầu cùng lúc cũng không tạo ra hai người tối cao. Thời gian O(log n) vì tìm theo khoá chính.
- **CSDL cũ** có nhiều quản trị viên ngang quyền: khi máy chủ khởi động, `keep_one_admin` giữ người tạo sớm nhất chưa bị khoá, những người còn lại thành đồng quản trị viên.

### Hồ sơ cá nhân
`GET` và `PUT /auth/profile` trong `auth/router.py`. Không nhận mã người dùng từ bên ngoài mà lấy từ token, nên không ai sửa được hồ sơ người khác.

- **Bảng riêng `user_profiles`**, khoá chính là mã người dùng: mỗi người tối đa một dòng, đọc và ghi theo khoá O(log n). Thêm bảng thì CSDL đang dùng không phải sửa; xoá tài khoản thì hồ sơ tự xoá theo.
- **Họ tên không tự đổi được**, vì hiện trong nhật ký hỏi đáp mà giảng viên xem lại; đổi được thì có thể giả tên người khác.

### Nhập danh sách lớp từ Excel
Mã nguồn: `auth/roster.py` (đọc và ghi tệp, không đụng CSDL) và `import_class` trong `auth/admin.py`. Thư viện `openpyxl` chỉ lấy nội dung từng ô, phần hiểu danh sách do nhóm viết.

1. **Tìm dòng tên cột** trong 30 dòng đầu, vì danh sách thật thường có tên trường, tên lớp ở trên. Tên cột được bỏ dấu, viết thường rồi so với các cách viết thường gặp (“Mã học viên”, “MSSV”, “Họ và tên”, “Họ đệm” + “Tên”).
2. **Đọc từng dòng, kiểm tra** thiếu mã, thiếu tên, mã sai dạng, trùng mã. Dòng lỗi được giữ lại kèm lý do để người dùng tìm lại trong Excel.
3. **So với tài khoản đã có:** chưa có thì tạo mới, đã có thì chỉ thêm vào lớp. Tài khoản giảng viên, quản trị viên bị bỏ qua. Tên đã lưu không bị ghi đè.
4. **Xem trước rồi mới ghi.** Khi ghi thì cả danh sách nằm trong một giao dịch: lỗi giữa chừng thì không ai được thêm.
5. **Trả về tệp tài khoản** có mật khẩu ngẫu nhiên. Tệp chỉ có một lần, vì CSDL chỉ giữ bản băm.

Độ phức tạp: O(số ô) để đọc, kiểm tra trùng mã bằng bảng băm O(1) mỗi dòng. Tốn thời gian nhất là băm mật khẩu (khoảng 0,25 giây mỗi cái) nên chạy song song trên nhiều nhân.

Giới hạn: 300 học viên và 2 MB mỗi tệp, chỉ nhận `.xlsx`. Nhập danh sách không gỡ người cũ khỏi lớp.

## 4. Câu hỏi vấn đáp có thể gặp
1. **401 khác 403 thế nào?** 401 là chưa đăng nhập hoặc token hỏng; 403 là đã đăng nhập nhưng không đủ quyền.
2. **Sửa vai trò trong token được không?** Không. Sửa nội dung thì chữ ký sai. Hơn nữa server lấy vai trò từ CSDL, không lấy từ token.
3. **JWT có được mã hoá không?** Không, chỉ được ký. Ai có token cũng đọc được nội dung, nên không đặt thông tin mật vào đó.
4. **Vì sao mật khẩu tối đa 72 byte?** Đó là giới hạn của bcrypt.
5. **Hạn chế?** Chưa thu hồi được riêng một token (chỉ thu hồi được tất cả phiên của một người, bằng cách đổi mật khẩu).
6. **Dấu vết mật khẩu trong token có làm lộ mật khẩu không?** Không. Đó là 16 ký tự đầu của SHA-256 tính trên bản băm bcrypt có muối, không suy ngược ra mật khẩu được.
7. **Vì sao nhập sai mật khẩu hiện tại lại trả 422 chứ không phải 401?** Phiên đăng nhập vẫn hợp lệ. Trả 401 thì giao diện hiểu là hết phiên và đẩy người dùng ra trang đăng nhập.
8. **Vì sao không lấy ngày sinh hay mã học viên làm mật khẩu ban đầu?** Người khác trong lớp đoán được. Mật khẩu ngẫu nhiên lấy từ `secrets`, không dùng `random` vì `random` đoán được chuỗi tiếp theo.
9. **Tệp Excel độc hại thì sao?** Giới hạn cả kích thước tệp lẫn kích thước sau khi giải nén (`.xlsx` là tệp nén, có thể nhỏ mà bung ra rất lớn). Khi ghi tệp tài khoản, mọi ô đều là chữ nên họ tên bắt đầu bằng `=` không thành công thức.
10. **Vì sao chỉ có một quản trị viên tối cao?** Để luôn rõ ai chịu trách nhiệm cuối, và để một tài khoản quản trị bị lộ không khoá được những quản trị viên khác.
11. **Vì sao chuyển quyền phải nhập lại mật khẩu?** Người chuyển không tự lấy lại được. Ai đó dùng máy đang đăng nhập sẵn cũng không chuyển được nếu không biết mật khẩu.
12. **Chặn dò mật khẩu thế nào?** (`login_guard.py`) Mỗi tên đăng nhập có một hàng đợi giờ của các lần thử. Mỗi lần thử, bỏ các mốc cũ hơn 15 phút ở đầu hàng đợi; còn đủ 10 mốc thì trả 429. Đăng nhập đúng thì xoá hàng đợi. Mỗi mốc vào và ra đúng một lần nên trung bình tốn O(1).
13. **Vì sao không đếm theo địa chỉ máy?** Cả lớp chung một Wi-Fi thường có chung địa chỉ, một người gõ sai sẽ chặn cả lớp. Đổi lại, người lạ có thể cố tình gõ sai để tạm chặn một tài khoản.
14. **Tên không có thật có bị chặn không?** Có, y như tên thật. Nếu không, kẻ dò sẽ biết tên nào có thật.
15. **Vì sao đổi mật khẩu và chuyển quyền có bộ đếm riêng?** Hai chức năng này hỏi mật khẩu của người đang đăng nhập, nên ai mượn được máy có thể dò ở đó. Nếu đếm chung với trang đăng nhập thì người lạ gõ sai ở ngoài cũng khoá được chúng. Hai chức năng đếm chung với nhau, theo mã người dùng, để không dò được gấp đôi số lần.
16. **Quản trị viên tối cao quên mật khẩu thì sao?** Chạy `scripts/dat_lai_admin.py` trên máy chủ. Không làm thành trang web, vì trang đó sẽ là đường vào cho kẻ tấn công. Ai chạy được lệnh trên máy chủ thì vốn đã mở được CSDL, nên tập lệnh không cho thêm quyền gì. Mật khẩu gõ ẩn, không nhận qua tham số vì cửa sổ lệnh lưu lại các lệnh đã gõ.
