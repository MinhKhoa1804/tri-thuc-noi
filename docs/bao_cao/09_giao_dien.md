# Giao diện và cách sử dụng

Giao diện viết bằng React, gồm 12 màn hình. Thanh điều hướng chỉ hiện những mục mà vai trò của người dùng được phép vào. Mọi quyền đều được máy chủ kiểm tra lại, nên ẩn mục trên giao diện chỉ để dễ dùng, không phải để bảo mật.

Các hình trong chương này chụp từ hệ thống đang chạy với 18 học liệu mẫu và tài khoản giả lập.

## 1. Đăng nhập và thư viện

![Màn hình đăng nhập](anh/dang_nhap.png)

![Thư viện: lọc theo học phần, chương, tên tài liệu](anh/thu_vien.png)

Trang thư viện liệt kê tài liệu người dùng được xem. Giảng viên có thêm nút tải học liệu lên.

![Trang chi tiết: thông tin, các phiên bản và quyền truy cập](anh/chi_tiet.png)

Người tải lên thấy trạng thái xử lý của từng phiên bản và đặt quyền xem, quyền tải theo vai trò hoặc theo lớp.

## 2. Tìm kiếm và đọc

![Tìm "danh sach lien ket doi" không dấu](anh/tim_kiem.png)

Người dùng gõ không dấu, hệ thống vẫn tìm ra trang viết có dấu và tô từ khoá trong đoạn trích. Bấm vào kết quả thì mở đúng trang đó.

![Trang đọc hiện hình trang gốc](anh/doc.png)

Trang đọc hiện hình giống bản gốc, có thể chuyển sang văn bản đã trích xuất để sao chép.

## 3. Hỏi trợ lý

![Trợ lý trả lời kèm nguồn](anh/hoi_dap.png)

Câu trả lời hiện dần từng câu. Bấm vào số nguồn thì khung bên phải hiện nguyên văn đoạn đã dùng, tên tài liệu và số trang, để người học đối chiếu. Cột bên trái là lịch sử trò chuyện, chỉ chính người đó xem được. Khi bắt đầu, trang gợi ý vài câu hỏi có trong học liệu của học phần đang chọn.

![Trợ lý từ chối khi học liệu không có thông tin](anh/hoi_dap_tu_choi.png)

## 4. Ôn tập

![Bản tóm tắt, mỗi ý kèm số trang](anh/on_tap_tom_tat.png)

![Câu trắc nghiệm ghép từ các thẻ](anh/on_tap_trac_nghiem.png)

## 5. Dành cho giảng viên và quản trị

![Xem lại câu hỏi của học viên và đánh dấu câu trả lời sai](anh/xem_lai.png)

![Thống kê truy cập, tài liệu dùng nhiều và chủ đề hỏi nhiều](anh/thong_ke.png)

Số liệu trong hình thống kê là các câu hỏi của bộ đo chất lượng chạy trong hai ngày, không phải lượt dùng của học viên thật.

![Quản trị tài khoản, lớp, học phần](anh/quan_tri.png)

Mọi trang có menu tài khoản ở góc phải thanh đầu trang: hồ sơ, đổi mật khẩu, đổi tài khoản, đăng xuất và chọn giao diện sáng, tối hoặc theo máy. Trình duyệt nhớ lựa chọn này.

Lần đầu đăng nhập, người dùng được dẫn qua từng trang bằng hướng dẫn ngắn, nội dung tuỳ theo vai trò. Đọc xong mỗi bước thì bấm “Đã rõ”; có thể bỏ qua và mở lại sau từ menu tài khoản.

Quản trị viên và giảng viên giao việc ở trang Thông báo, mở bằng chuông trên thanh đầu trang. Mỗi thông báo có yêu cầu cụ thể và hạn hoàn thành, được xem lại trước khi gửi. Việc cần làm ngay mang nhãn “Khẩn” và nằm trên đầu danh sách của người nhận cho tới khi họ bấm “Đã hoàn thành”. Người gửi xem được ai chưa đọc, ai chưa xong.

Giao diện cài được như một ứng dụng trên điện thoại và máy tính: có biểu tượng riêng và mở ra không có thanh địa chỉ. Ứng dụng vẫn cần kết nối tới máy chủ.

## 6. Trên điện thoại

![Trang tìm kiếm trên màn hình rộng 390 điểm ảnh](anh/dien_thoai.png)

Thanh điều hướng thu gọn thành một nút, các khung xếp lại theo chiều dọc.

## 7. Một kịch bản sử dụng đầy đủ

1. Quản trị tạo lớp, nhập danh sách học viên từ tệp Excel, nhận tệp chứa mật khẩu ban đầu để phát cho lớp.
2. Giảng viên tải giáo trình lên, ghi căn cứ được phép dùng, cấp quyền xem cho lớp. Hệ thống đọc tệp ở nền và báo khi xong.
3. Học viên tìm khái niệm cần học, mở đúng trang, hoặc hỏi trợ lý và đối chiếu với đoạn nguồn.
4. Giảng viên chọn một chương để sinh bộ ôn tập, xoá thẻ sai, rồi công bố cho học viên.
5. Cuối tuần, giảng viên xem chủ đề được hỏi nhiều để chọn nội dung cần giảng lại, và sửa những câu trợ lý trả lời sai.
6. Quản trị chạy lệnh sao lưu sang ổ đĩa khác.
