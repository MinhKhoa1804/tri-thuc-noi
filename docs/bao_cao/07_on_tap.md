# Mô-đun ôn tập: tóm tắt, thẻ ghi nhớ, trắc nghiệm

Người trình bày: Nguyễn Đức Anh. Mã nguồn: `backend/app/modules/study/`. Đây là chức năng nâng cao.

## 1. Bài toán

Từ một chương học liệu, sinh bản tóm tắt theo mục, các thẻ *khái niệm – mô tả* và câu trắc nghiệm bốn lựa chọn. Mọi ý đều kèm số trang. Giảng viên duyệt rồi công bố thì học viên mới thấy.

Khó khăn chính: mô hình ngôn ngữ nhỏ chạy trên CPU chỉ đọc được khoảng 4.096 token mỗi lần và có thể bịa. Vì vậy nhóm không đưa cả chương cho mô hình, mà dùng thuật toán chọn phần quan trọng trước và kiểm tra kết quả sau.

**Phần dùng sẵn:** mô hình `qwen2.5:3b` chạy bằng Ollama. **Phần nhóm tự viết:** các bước còn lại.

## 2. Cấu trúc dữ liệu

| Cấu trúc | Nội dung |
|---|---|
| Bảng `study_sets`, `study_points`, `study_cards` | Bộ ôn tập, ý tóm tắt, thẻ; gắn với **phiên bản** tài liệu để số trang luôn đúng |
| Đồ thị câu | Đỉnh là câu, cạnh có trọng số là độ giống nhau giữa hai câu |
| Tập từ của mỗi thẻ | Tính độ giống Jaccard khi bỏ trùng |

## 3. Thuật toán

### 3.1. Tóm tắt bằng TextRank

1. Chia chương thành mục theo dòng tiêu đề có số; mục quá ngắn thì gộp.
2. Tách câu; bỏ mã nguồn, bài tập, chú thích hình.
3. Dựng đồ thị: hai câu có càng nhiều từ chung thì cạnh càng nặng.
4. Lặp 30 vòng, giống PageRank: `điểm(i) = 0,15 + 0,85 · Σ điểm(j) · nặng(i,j) / tổng_nặng(j)`.
5. Đưa các câu điểm cao (tối đa 900 ký tự) cho mô hình viết gọn thành 2–3 ý.
6. Kiểm tra căn cứ: ít nhất 75% số từ của mỗi ý phải có trong câu gốc; con số và từ phủ định phải có đủ. Không đạt thì bỏ ý đó.

### 3.2. Thẻ ghi nhớ

1. Chấm điểm từng đoạn theo dấu hiệu định nghĩa ("là", "dùng để", "gồm") và chọn đoạn trải đều cả chương.
2. Mô hình rút tối đa ba cặp khái niệm – mô tả từ mỗi đoạn.
3. Kiểm tra căn cứ: khái niệm phải có nguyên văn trong đoạn, và 70% số từ của mô tả phải nằm gần chỗ nhắc khái niệm.
4. Bỏ thẻ trùng tên, hoặc có độ giống Jaccard trên 0,6.

### 3.3. Ghép câu trắc nghiệm

Đáp án sai là mô tả của ba khái niệm khác ở trang gần nhất. Nhóm từng để mô hình tự viết đáp án sai, nhưng nó hay viết ra câu cũng đúng.

### 3.4. Xoá một bộ khi đang sinh

Trong lúc bộ ôn tập đang được sinh, giảng viên có thể sang trang khác; giao diện hỏi lại máy chủ mỗi 4 giây và hiện thông báo khi xong hoặc khi lỗi.

SQLite cấp lại số của bộ vừa xoá cho bộ tạo sau. Nếu luồng nền chỉ hỏi "còn bộ số này không" thì nội dung của bộ cũ có thể ghi nhầm vào bộ mới. Vì vậy trước mỗi lần ghi, hệ thống so cả số lẫn thời điểm tạo, trong cùng giao dịch với việc ghi.

## 4. Độ phức tạp

| Bước | Thời gian |
|---|---|
| Chia mục, tách câu, chấm điểm đoạn | O(n) theo số ký tự |
| TextRank một mục | O(s² · w), với s câu, mỗi câu w từ |
| Bỏ trùng thẻ | O(t²), t ≤ 30 |
| Ghép trắc nghiệm | O(t² log t) |

## 5. Kết quả thử nghiệm

| Học liệu | Việc | Thời gian |
|---|---|---|
| Tin học cơ bản, chương 6 (5 trang) | 10 thẻ | 2 phút |
| Giáo trình lập trình (36 trang) | 10 thẻ | 4 phút |
| Giáo trình lập trình, chương 1 (76 trang) | tóm tắt 12 mục | 4 phút |

Đo trên máy i7-7600U, không có card đồ hoạ. TextRank chạy dưới 0,2 giây mỗi mục; phần còn lại là thời gian chờ mô hình. Đọc lại 10 thẻ của bộ đầu tiên thì 9 thẻ dùng được. Đây là lần xem nhanh trên một bộ, chưa phải đánh giá có hệ thống.

## 6. Hạn chế và hướng phát triển

- Kiểm tra theo từ không phát hiện được lỗi về nghĩa, ví dụ gộp hai khái niệm. Vì vậy bắt buộc có bước giảng viên duyệt.
- Bước chia mục dựa vào dòng có đánh số, nên có thể nhận nhầm một bước của thuật toán ("2. Gán m...") là tiêu đề mục.
- Giảng viên mới xoá được thẻ sai, chưa sửa được chữ.
- Hướng phát triển: cho sửa thẻ, lưu kết quả ôn tập của học viên, nhắc ôn theo lịch lặp lại ngắt quãng.
