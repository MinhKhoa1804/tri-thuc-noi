# Kết luận và hướng phát triển

## 1. Kết quả đạt được

Hệ thống có đủ bảy chức năng bắt buộc và ba chức năng nâng cao của đề. Các con số chính:

| Phần | Kết quả |
|---|---|
| Đọc tệp | Xử lý được cả 18 học liệu thử, 456 trang, gồm hai bản scan |
| Tìm kiếm | Trang đúng đứng đầu ở 27/30 truy vấn, nằm trong 3 kết quả đầu ở cả 30 truy vấn |
| Trợ lý | Trả lời đúng 31/45 câu có trong học liệu; trên 20 câu kiểm tra riêng là 11/16 |
| Dẫn nguồn | Đúng trang ở 40/45 câu |
| Kiểm thử tự động | 321 trường hợp, tất cả đều đạt |

Phần cốt lõi do nhóm tự xây dựng, không dùng thư viện tìm kiếm hay cơ sở dữ liệu vector: chỉ mục ngược và BM25, chia đoạn, kho vector, trộn hạng, các bước chống bịa, TextRank và gom chủ đề.

## 2. Bài học rút ra

1. **Dữ liệu thật tìm ra lỗi mà dữ liệu tự tạo không có.** Lỗi mất dấu cách ở tệp PDF chỉ lộ ra khi nạp giáo trình 322 trang. Trước đó mọi kiểm thử đều đạt.
2. **Phải đo rồi mới sửa.** Bước kiểm tra chủ đề từng giao cho mô hình ngôn ngữ vì cho rằng nó hiểu nghĩa tốt hơn. Đo trên 24 cặp thì cách so từ khoá vừa đúng hơn vừa nhanh hơn.
3. **Mỗi lần sửa có thể sinh lỗi mới.** Bộ lọc căn cứ làm hỏng ba câu đang đúng một phần, và chỉ phát hiện được nhờ đọc lại từng câu trả lời.
4. **Không nên tin hẳn điểm chấm tự động.** Máy chấm theo từ khoá cho cả câu "vào trước ra sau hoặc vào trước ra trước" là đúng.
5. **Viết lại yêu cầu cho mô hình chưa chắc tốt hơn.** Một bản hướng dẫn mới làm trợ lý chạy nhanh hơn nhưng chỉ đúng 5/7 câu thử, so với 7/7 của bản cũ, nên nhóm đã bỏ.

## 3. Hạn chế

| Hạn chế | Ảnh hưởng |
|---|---|
| Khoảng một phần ba câu trả lời của trợ lý chưa đúng hoặc thiếu ý | Người học phải đối chiếu với trang nguồn; giảng viên cần xem lại nhật ký |
| Mỗi câu trả lời mất khoảng 39 giây trên máy không có card đồ hoạ | Nhiều người hỏi cùng lúc thì phải chờ, hoặc nhận thông báo trợ lý đang bận |
| Bộ đo nhỏ, câu hỏi soạn từ chính học liệu | Chất lượng với câu hỏi thật có thể thấp hơn |
| Chưa thử tải với nhiều người dùng đồng thời | Chưa biết giới hạn thật của hệ thống |
| OCR kém với công thức và bảng nhiều cột | Tìm và hỏi về công thức trong bản scan dễ sai |
| Chưa giới hạn số lần đăng nhập sai, chưa sao lưu tự động | Cần bổ sung trước khi dùng thật |

## 4. Hướng phát triển

**Gần, làm được với kiến trúc hiện tại**

- Đặt lịch sao lưu tự động và mã hoá bản sao lưu.
- Giới hạn số lần đăng nhập sai.
- Cho giảng viên sửa chữ trên thẻ ghi nhớ, không chỉ xoá.
- Lưu kết quả tự ôn của học viên và nhắc ôn lại theo lịch giãn cách.

**Xa hơn**

- Chạy trên máy có card đồ hoạ để dùng mô hình lớn hơn. Chỉ cần đổi một biến cấu hình, rồi đo lại bằng chính bộ câu hỏi hiện có.
- Dùng những câu giảng viên đã sửa làm bộ đo lớn dần theo thời gian.
- Chuyển sang PostgreSQL và chỉ mục vector gần đúng (HNSW) khi kho lên tới hàng trăm nghìn đoạn.
- Liên kết với hệ thống quản lý học tập của Học viện qua API, dùng chung tài khoản và danh sách lớp.
- Nhận dạng riêng vùng công thức và bảng trong bản scan.
