# Giải thích phần ôn tập: thẻ ghi nhớ và câu trắc nghiệm (`study`)

Người trình bày: Nguyễn Đức Anh. Mã nguồn: `backend/app/modules/study/`. Đây là chức năng nâng cao N2. Phần tóm tắt theo chương chưa làm.

## 1. Mô-đun làm gì
Giảng viên chọn một tài liệu và một chương. Hệ thống rút ra các thẻ *khái niệm – mô tả* kèm số trang, rồi ghép thành câu trắc nghiệm bốn lựa chọn. Giảng viên duyệt, xoá thẻ sai, bấm công bố thì học viên mới thấy.

| Tệp | Nhiệm vụ |
|---|---|
| `cards.py` | Thuật toán: nhận chương, chọn đoạn, kiểm tra thẻ, ghép trắc nghiệm |
| `service.py` | Quyền, lưu CSDL, sinh từng bước |
| `jobs.py` | Luồng nền, vì sinh một bộ mất vài phút |

**Phần dùng sẵn:** mô hình `qwen2.5:3b` chạy bằng Ollama trên máy chủ. **Phần nhóm tự viết:** mọi bước còn lại.

## 2. Các bước
1. **Nhận chương.** Tìm dòng dạng "Chương 2. ..." có dấu ngắt sau số, nên câu "Chương 2 tập trung vào..." không bị nhầm. Trang có từ ba tiêu đề trở lên là mục lục, bỏ qua.
2. **Chọn đoạn.** Chấm điểm từng đoạn: nhiều từ kiểu "là", "dùng để", "gồm" thì điểm cao; mục lục, bài tập, mã nguồn thì loại. Sau đó chia phạm vi thành nhiều phần bằng nhau và lần lượt lấy đoạn tốt nhất mỗi phần, để thẻ trải đều cả chương.
3. **LLM rút thẻ.** Mỗi lần đọc một đoạn, trả về tối đa ba cặp khái niệm – mô tả.
4. **Kiểm tra căn cứ.** Khái niệm phải có nguyên văn trong đoạn, và ít nhất 70% số từ của mô tả nằm gần một chỗ nhắc tới khái niệm đó. Mô tả nhắc lại tên khái niệm thì loại vì lộ đáp án.
5. **Bỏ trùng.** Trùng tên (không phân biệt dấu), hoặc hai mô tả có độ giống Jaccard trên 0,6.
6. **Ghép trắc nghiệm.** Ba đáp án sai lấy từ thẻ ở trang gần nhất. Hai thẻ quá giống nhau thì không dùng làm đáp án sai cho nhau.

## 3. Độ phức tạp
| Việc | Độ phức tạp |
|---|---|
| Nhận chương, chấm điểm đoạn | O(n) theo số ký tự |
| Chọn đoạn | O(c log c), với c là số đoạn |
| Bỏ trùng | O(t²), với t là số thẻ (tối đa 30) |
| Ghép trắc nghiệm | O(t² log t) |
| Gọi LLM | Chiếm gần như toàn bộ thời gian |

Đo thử với mô hình thật trên máy i7-7600U, không có card đồ hoạ:

| Học liệu | Số thẻ | Thời gian |
|---|---|---|
| Tài liệu tin học cơ bản, chương 6 | 10 | 2 phút |
| Giáo trình lập trình, 36 trang | 10 | 4 phút |

Đọc lại 10 thẻ của bộ thứ nhất: 9 thẻ dùng được, 1 thẻ vô nghĩa. Đây là lần xem nhanh trên một bộ, chưa phải đánh giá chính thức.

## 4. Hạn chế
- Vẫn có thẻ sai hoặc vụng lọt qua, nên bắt buộc có bước giảng viên duyệt. Chưa sửa được chữ trên thẻ, chỉ xoá được.
- Chỉ hỏi về khái niệm; chưa sinh được bài tập tính toán hay viết mã.
- Chương chỉ nhận ra khi tiêu đề ghi rõ "Chương", "Phần" kèm số. Không nhận ra thì giảng viên tự nhập khoảng trang.
- Trong lúc sinh thẻ, người hỏi trợ lý phải chờ lâu hơn vì cùng dùng một mô hình.
- Chưa lưu điểm và tiến độ của học viên.

## 5. Câu hỏi vấn đáp có thể gặp
1. **Vì sao không để LLM tự viết đáp án sai?** Nhóm đã thử: mô hình nhỏ viết cả những câu cũng đúng. Ví dụ hỏi chức năng của CPU, "đáp án sai" chỉ đổi chữ "máy" thành "máy tính". Lấy mô tả của khái niệm khác thì tránh được, lại nhanh hơn.
2. **Làm sao biết thẻ không bịa?** Bước 4 đối chiếu từng thẻ với đoạn gốc, và mỗi thẻ có đường dẫn tới đúng trang. Cách đối chiếu theo từ không hiểu nghĩa, nên vẫn cần giảng viên.
3. **Vì sao phải xét từ ở gần khái niệm?** Một đoạn có thể nói về nhiều khái niệm. Nếu xét cả đoạn, mô tả của RAM gán nhầm cho ổ cứng vẫn lọt.
4. **Tài liệu có phiên bản mới thì bộ cũ ra sao?** Bộ ôn tập gắn với phiên bản, nên số trang vẫn đúng với bản cũ. Muốn theo bản mới thì sinh bộ mới.
5. **Máy chủ tắt giữa chừng thì sao?** Trạng thái nằm trong CSDL, lần bật sau bộ đó được sinh lại từ đầu, không bị trùng thẻ.
6. **Học viên có xem được đáp án bằng công cụ của trình duyệt không?** Có. Đây là bài tự ôn, không tính điểm, nên chấp nhận được.
