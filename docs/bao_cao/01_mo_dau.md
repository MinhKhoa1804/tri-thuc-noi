# Mở đầu

## 1. Bài toán

Học liệu của một học phần thường nằm rải rác: giáo trình trong máy của giảng viên, slide gửi qua nhóm chat, đề cương trong thư điện tử, tài liệu cũ chỉ còn bản scan. Học viên gặp ba khó khăn:

1. **Khó tìm.** Muốn tìm một khái niệm thì phải mở từng tệp. Tài liệu scan không tìm được bằng chữ. Nhiều tệp PDF tìm không ra dù nhìn thấy chữ, vì mã ký tự bên trong khác với chữ gõ từ bàn phím.
2. **Khó hỏi.** Ngoài giờ lên lớp không có ai giải đáp ngay. Hỏi công cụ AI phổ biến trên mạng thì câu trả lời có thể không theo giáo trình đang học, và không chỉ ra được trang nào để đối chiếu.
3. **Khó kiểm soát phiên bản.** Một tài liệu được gửi nhiều lần thì không rõ bản nào mới nhất.

Phía giảng viên cũng thiếu thông tin: không biết học viên đọc tài liệu nào, vướng ở phần nào.

**Tri Thức Nội** gom học liệu về một nơi, phân quyền theo vai trò và lớp, cho tìm kiếm toàn văn tiếng Việt, và có trợ lý trả lời câu hỏi dựa trên chính học liệu đó. Mỗi câu trả lời đều kèm tên tài liệu và số trang.

## 2. Ý nghĩa ứng dụng

| Đối tượng | Lợi ích |
|---|---|
| Học viên | Tìm trong mọi học liệu của lớp bằng một ô tìm kiếm; hỏi bài ngoài giờ; tự ôn bằng thẻ ghi nhớ và câu trắc nghiệm |
| Giảng viên | Quản lý phiên bản; biết tài liệu nào được dùng nhiều, chủ đề nào được hỏi nhiều để giảng kỹ hơn; sửa được câu trả lời sai của trợ lý |
| Học viện | Tài liệu scan trở thành tài liệu tìm kiếm được; học liệu và câu hỏi không gửi ra ngoài, vì mọi mô hình chạy trên máy chủ nội bộ |

Điểm cuối quan trọng với học liệu nội bộ. Phần lớn trợ lý AI hiện nay chạy trên máy chủ của nhà cung cấp, nên muốn dùng thì phải gửi tài liệu ra ngoài. Hệ thống này chạy được cả khi máy chủ không nối mạng.

## 3. Yêu cầu của đề và mức độ hoàn thành

| Yêu cầu bắt buộc | Tình trạng | Trình bày ở |
|---|---|---|
| Quản lý học liệu theo học phần, chương, tác giả, phiên bản; phân quyền xem và tải | Đã có | Chương 8 |
| Tải lên PDF, DOCX, PPTX; trích xuất văn bản; OCR tiếng Việt | Đã có | Chương 4 |
| Tìm kiếm toàn văn có dấu, không dấu; xếp hạng BM25; đoạn trích và số trang | Đã có | Chương 5 |
| Trợ lý RAG có dẫn nguồn, nói rõ khi học liệu không có thông tin | Đã có; đúng khoảng 2/3 số câu hỏi thử | Chương 6 |
| Giảng viên xem câu hỏi, đánh dấu câu trả lời sai | Đã có | Chương 6, 9 |
| Thống kê truy cập, tài liệu dùng nhiều, chủ đề hỏi nhiều | Đã có | Chương 8 |
| Chỉ dùng học liệu được phép hoặc công khai | Bắt buộc ghi căn cứ sử dụng khi tải lên | Chương 8, 10 |

| Chức năng nâng cao | Tình trạng | Trình bày ở |
|---|---|---|
| Chạy mô hình ngôn ngữ cục bộ | Đã có | Chương 6 |
| Sinh câu hỏi ôn tập, thẻ ghi nhớ, tóm tắt theo chương | Đã có | Chương 7 |
| Đánh giá trợ lý trên 50 câu hỏi mẫu | Đã đo ba lần, thêm 20 câu kiểm tra riêng | Chương 6, 10 |

Ngoài yêu cầu của đề, hệ thống có thêm: quản trị tài khoản và lớp, nhập danh sách lớp từ Excel, sao lưu và phục hồi dữ liệu có kiểm tra toàn vẹn.

## 4. Phạm vi

- Quy mô nhắm tới là một khoa: vài nghìn trang học liệu, chạy trên một máy chủ. Nhóm chưa thử tải với nhiều người dùng cùng lúc.
- Ngôn ngữ chính là tiếng Việt, có lẫn thuật ngữ tiếng Anh.
- Toàn bộ tài khoản, họ tên, lớp trong báo cáo là dữ liệu giả lập. Học liệu thử nghiệm là tài liệu công khai có giấy phép cho dùng lại.
- Chưa làm: ứng dụng di động riêng (giao diện web dùng được trên điện thoại), đọc công thức toán và chữ viết tay, liên kết với hệ thống LMS.

## 5. Bố cục báo cáo

Chương 2 nêu lý do chọn nền tảng. Chương 3 trình bày kiến trúc và thiết kế dữ liệu chung. Chương 4 đến 8 đi vào từng mô-đun: bài toán, cấu trúc dữ liệu, thuật toán, độ phức tạp, kết quả thử. Chương 9 giới thiệu giao diện. Chương 10 trình bày dữ liệu thử nghiệm và kết quả kiểm thử. Chương 11 là kết luận và hướng phát triển.
