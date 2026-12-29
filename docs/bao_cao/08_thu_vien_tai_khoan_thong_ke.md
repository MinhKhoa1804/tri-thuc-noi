# Mô-đun thư viện, tài khoản, thống kê và sao lưu

Người trình bày: Nguyễn Lê Minh Khoa. Mã nguồn: `backend/app/modules/{library,auth,analytics}/`, `backend/app/core/`.

## 1. Bài toán

- Quản lý học liệu theo học phần → chương → tài liệu → phiên bản.
- Mỗi người chỉ xem, tải được tài liệu được cấp quyền, ở mọi chức năng.
- Cho giảng viên biết học viên dùng tài liệu nào và hỏi nhiều về chủ đề gì.
- Cho giảng viên biết học viên nào đã làm trắc nghiệm ôn tập, mấy điểm; cho quản trị viên biết ai đã giao việc gì.
- Dữ liệu sao lưu và khôi phục được.

## 2. Cấu trúc dữ liệu

| Bảng | Vai trò |
|---|---|
| `users`, `class_groups`, bảng nối lớp – thành viên | Tài khoản, bốn vai trò, lớp |
| `user_profiles` | Email, điện thoại, giới thiệu do người dùng tự điền |
| `courses`, `chapters` | Học phần và chương có thứ tự |
| `documents`, `document_versions` | Tài liệu và các phiên bản, kèm mã băm SHA-256, trạng thái xử lý |
| `document_access` | Quyền xem, tải theo vai trò hoặc theo lớp |
| `page_texts` | Văn bản từng trang |
| `qa_logs`, `access_logs` | Nhật ký hỏi đáp và truy cập |

Tệp gốc lưu trên đĩa với tên ngẫu nhiên; CSDL chỉ giữ đường dẫn và mã băm, nên CSDL nhỏ và sao lưu nhanh.

## 3. Thiết kế và thuật toán

### 3.1. Phân quyền

| Vai trò | Xem, tải | Quản lý |
|---|---|---|
| Quản trị viên tối cao, đồng quản trị viên | Tất cả | Tất cả |
| Giảng viên | Tài liệu mình tạo và tài liệu được cấp quyền | Tài liệu mình tạo |
| Học viên | Tài liệu được cấp quyền theo vai trò hoặc lớp | Không |

Điều kiện quyền nằm ngay trong câu SQL. Tìm kiếm và trợ lý cùng dùng một hàm trả về tập phiên bản được xem, nên không có đường vòng để đọc tài liệu bị ẩn. Tài liệu mới mặc định riêng tư.

Hệ thống có đúng một quản trị viên tối cao. Đồng quản trị viên làm được mọi việc quản trị, trừ thêm, sửa, khoá, xoá quản trị viên khác. Quyền tối cao chỉ chuyển được cho một đồng quản trị viên, sau khi nhập lại mật khẩu; việc hạ quyền người cũ và nâng quyền người mới nằm trong một giao dịch nên không bao giờ có hai người cùng giữ quyền.

### 3.2. Tải tệp lên

Đọc tệp theo khối 1 MB: vừa ghi đĩa, vừa cộng dung lượng, vừa tính SHA-256. Định dạng được kiểm tra bằng nội dung, không tin phần mở rộng. Tệp trùng với phiên bản hiện tại bị từ chối nhờ so mã băm.

### 3.3. Đăng nhập

Mật khẩu băm bằng bcrypt có muối. Sau khi đăng nhập, máy chủ cấp JWT có chữ ký. Token mang dấu vết của mật khẩu, nên đổi mật khẩu hoặc khoá tài khoản thì mọi phiên cũ hết hiệu lực ngay.

Ở trang hồ sơ, mỗi người chỉ sửa được email, điện thoại và giới thiệu của mình. Họ tên, vai trò và lớp do quản trị viên quản lý, vì họ tên hiện trong nhật ký hỏi đáp mà giảng viên xem lại.

### 3.4. Nhập danh sách lớp từ Excel

Tìm dòng tên cột trong 30 dòng đầu, so tên cột sau khi bỏ dấu với các cách viết thường gặp ("Mã học viên", "MSSV"...). Mã trùng được phát hiện bằng bảng băm. Người dùng xem trước rồi mới ghi, và cả danh sách nằm trong một giao dịch.

### 3.5. Gom chủ đề hỏi nhiều

Thuật toán tham lam giống bài toán phủ tập hợp: lấy mọi cụm 2–4 âm tiết của các câu hỏi; chọn cụm có (số câu chứa cụm × số âm tiết) lớn nhất làm một chủ đề; bỏ các câu đó ra rồi lặp lại.

Nhóm đã so với cách gom bằng vector nhúng trên ba bộ câu hỏi tự soạn có gán nhãn. Ở bộ chỉ dùng để kiểm tra (30 câu), cách từ khoá đạt F1 = 0,92, còn vector đạt 0,61 ở ngưỡng tốt nhất.

### 3.6. Sao lưu và phục hồi

Chụp CSDL trước, chép tệp sau, nên bản sao lưu không bao giờ nhắc tới tệp bị thiếu. Mỗi tệp có mã băm để phát hiện hỏng hóc. Khi phục hồi, CSDL được thay bằng thao tác đổi tên tệp là thao tác nguyên tử, nên mất điện giữa chừng không để lại trạng thái dở dang.

## 4. Độ phức tạp

| Thao tác | Thời gian |
|---|---|
| Lưu tệp, sao lưu, phục hồi | O(dung lượng); bộ nhớ khoảng 1 MB cho mỗi lần đọc |
| Kiểm tra quyền | Một truy vấn CSDL cho mỗi yêu cầu |
| Nhập danh sách lớp | O(số ô); tốn nhất là băm mật khẩu, khoảng 0,25 giây mỗi tài khoản, chạy song song |
| Gom chủ đề | O(k · c), với k chủ đề, c cụm từ dùng chung |

## 5. Kết quả thử nghiệm

- Nhập lớp 35 dòng: tạo 30 tài khoản trong khoảng 3 giây; nhập lại lần hai không sinh bản ghi trùng.
- Gom chủ đề 3.000 câu hỏi: 2–5 giây lần đầu, dưới 0,2 giây các lần sau nhờ nhớ kết quả tách từ.
- Các quy tắc quyền có kiểm thử tự động cho cả bốn vai trò, gồm trường hợp cố đọc, tìm và hỏi về tài liệu không được xem.

## 6. Hạn chế và hướng phát triển

- Chưa quét virus tệp tải lên.
- Sao lưu chưa tự chạy theo lịch, và bản sao lưu chưa được mã hoá.
- Hướng phát triển: đăng nhập bằng tài khoản chung của Học viện, liên kết với hệ thống LMS qua API.
