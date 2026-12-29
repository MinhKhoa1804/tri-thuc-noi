# Giải thích phần ôn tập: tóm tắt, thẻ ghi nhớ và câu trắc nghiệm (`study`)

Người trình bày: Nguyễn Đức Anh. Mã nguồn: `backend/app/modules/study/`. Đây là chức năng nâng cao N2.

## 1. Mô-đun làm gì
Giảng viên chọn một tài liệu và một chương. Hệ thống viết bản tóm tắt theo từng mục, rút ra các thẻ *khái niệm – mô tả*, rồi ghép thẻ thành câu trắc nghiệm bốn lựa chọn. Ý nào, thẻ nào cũng kèm số trang. Giảng viên duyệt, xoá phần sai, bấm công bố thì học viên mới thấy.

| Tệp | Nhiệm vụ |
|---|---|
| `summary.py` | Thuật toán tóm tắt: chia mục, TextRank, kiểm tra từng ý |
| `cards.py` | Thuật toán thẻ: nhận chương, chọn đoạn, kiểm tra thẻ, ghép trắc nghiệm |
| `service.py` | Quyền, lưu CSDL, sinh từng bước (tóm tắt trước, thẻ sau) |
| `jobs.py` | Luồng nền, vì sinh một bộ mất vài phút |

**Phần dùng sẵn:** mô hình `qwen2.5:3b` chạy bằng Ollama trên máy chủ. **Phần nhóm tự viết:** mọi bước còn lại.

## 2. Tóm tắt chương
1. **Chia mục.** Dòng dạng "3. Wi-Fi" mở một mục mới. Mục quá ngắn gộp vào mục trước; quá 12 mục thì gộp dần hai mục liền nhau ngắn nhất. Chương không có mục thì chia đều theo độ dài.
2. **Tách câu.** Nối lại dòng bị ngắt giữa câu. Bỏ mã nguồn, bài tập, chú thích hình, câu ví dụ.
3. **TextRank chọn câu.** Mỗi câu là một đỉnh của đồ thị, hai câu càng nhiều từ chung thì cạnh nối càng nặng. Câu quan trọng là câu giống nhiều câu quan trọng khác, tính lặp 30 vòng như PageRank xếp hạng trang web:

   `điểm(i) = 0,15 + 0,85 · Σ điểm(j) · nặng(i,j) / tổng_nặng(j)`

   Từ có ở nhiều câu ("là", "của") được trọng số idf thấp. Câu mở đầu kiểu "Cách này giúp..." bị hạ điểm vì đọc riêng không hiểu.
4. **LLM viết gọn.** Chỉ đưa cho mô hình các câu đã chọn (tối đa 900 ký tự), viết thành 2–3 ý.
5. **Kiểm tra căn cứ.** Ít nhất 75% số từ của ý phải có trong các câu gốc; con số và từ phủ định thì phải có đủ. Không đạt thì bỏ; bỏ hết thì dùng nguyên văn hai câu gốc.

## 3. Thẻ ghi nhớ và trắc nghiệm
1. **Nhận chương.** Tìm dòng dạng "Chương 2. ..." có dấu ngắt sau số, nên câu "Chương 2 tập trung vào..." không bị nhầm. Trang có từ ba tiêu đề trở lên là mục lục, bỏ qua.
2. **Chọn đoạn.** Chấm điểm từng đoạn: nhiều từ kiểu "là", "dùng để", "gồm" thì điểm cao; mục lục, bài tập, mã nguồn thì loại. Sau đó chia phạm vi thành nhiều phần bằng nhau và lần lượt lấy đoạn tốt nhất mỗi phần, để thẻ trải đều cả chương.
3. **LLM rút thẻ.** Mỗi lần đọc một đoạn, trả về tối đa ba cặp khái niệm – mô tả.
4. **Kiểm tra căn cứ.** Khái niệm phải có nguyên văn trong đoạn, và ít nhất 70% số từ của mô tả nằm gần một chỗ nhắc tới khái niệm đó. Mô tả nhắc lại tên khái niệm thì loại vì lộ đáp án.
5. **Bỏ trùng.** Trùng tên (không phân biệt dấu), hoặc hai mô tả có độ giống Jaccard trên 0,6.
6. **Ghép trắc nghiệm.** Ba đáp án sai lấy từ thẻ ở trang gần nhất. Hai thẻ quá giống nhau thì không dùng làm đáp án sai cho nhau.

## 4. Độ phức tạp
| Việc | Độ phức tạp |
|---|---|
| Chia mục, tách câu | O(n) theo số ký tự |
| TextRank một mục | O(s² · w), với s là số câu, w là số từ mỗi câu |
| Nhận chương, chấm điểm đoạn | O(n) theo số ký tự |
| Chọn đoạn | O(c log c), với c là số đoạn |
| Bỏ trùng | O(t²), với t là số thẻ (tối đa 30) |
| Ghép trắc nghiệm | O(t² log t) |
| Gọi LLM | Chiếm gần như toàn bộ thời gian |

Đo thử với mô hình thật trên máy i7-7600U, không có card đồ hoạ:

| Học liệu | Việc | Thời gian |
|---|---|---|
| Tin học cơ bản, chương 6 (5 trang) | 10 thẻ | 2 phút |
| Giáo trình lập trình, 36 trang | 10 thẻ | 4 phút |
| Giáo trình lập trình, chương 1 (76 trang) | tóm tắt 12 mục | 4 phút |

Riêng TextRank chạy dưới 0,2 giây mỗi mục. Mỗi lần gọi LLM viết tóm tắt mất 15–23 giây.

Đọc lại 10 thẻ của bộ thứ nhất: 9 thẻ dùng được, 1 thẻ vô nghĩa. Đây là lần xem nhanh trên một bộ, chưa phải đánh giá chính thức.

## 5. Hạn chế
- Bản tóm tắt đôi khi có ý phụ (một ví dụ, chữ trong hình vẽ), hoặc gộp hai khái niệm làm sai nghĩa. Kiểm tra theo từ không phát hiện được lỗi này.
- Mỗi mục chỉ có 2–3 ý, nên mục dài sẽ bỏ qua nhiều chi tiết.
- Vẫn có thẻ sai hoặc vụng lọt qua, nên bắt buộc có bước giảng viên duyệt. Chưa sửa được chữ, chỉ xoá được.
- Chỉ hỏi về khái niệm; chưa sinh được bài tập tính toán hay viết mã.
- Chương chỉ nhận ra khi tiêu đề ghi rõ "Chương", "Phần" kèm số. Không nhận ra thì giảng viên tự nhập khoảng trang.
- Trong lúc sinh, người hỏi trợ lý phải chờ lâu hơn vì cùng dùng một mô hình.
- Chỉ lưu điểm khi học viên làm hết phần trắc nghiệm; phần lật thẻ và lượt làm dở chỉ nhớ trong trình duyệt.

## 6. Câu hỏi vấn đáp có thể gặp
1. **Vì sao không để LLM tự viết đáp án sai?** Nhóm đã thử: mô hình nhỏ viết cả những câu cũng đúng. Ví dụ hỏi chức năng của CPU, "đáp án sai" chỉ đổi chữ "máy" thành "máy tính". Lấy mô tả của khái niệm khác thì tránh được, lại nhanh hơn.
2. **Làm sao biết thẻ không bịa?** Bước kiểm tra căn cứ đối chiếu từng thẻ với đoạn gốc, và mỗi thẻ có đường dẫn tới đúng trang. Cách đối chiếu theo từ không hiểu nghĩa, nên vẫn cần giảng viên.
3. **Vì sao phải xét từ ở gần khái niệm?** Một đoạn có thể nói về nhiều khái niệm. Nếu xét cả đoạn, mô tả của RAM gán nhầm cho ổ cứng vẫn lọt.
4. **Tài liệu có phiên bản mới thì bộ cũ ra sao?** Bộ ôn tập gắn với phiên bản, nên số trang vẫn đúng với bản cũ. Muốn theo bản mới thì sinh bộ mới.
5. **Máy chủ tắt giữa chừng thì sao?** Trạng thái nằm trong CSDL, lần bật sau bộ đó được sinh lại từ đầu, không bị trùng nội dung.
6. **Học viên có xem được đáp án bằng công cụ của trình duyệt không?** Có. Điểm có lưu để giảng viên theo dõi ai đã ôn, nhưng đây vẫn là bài tự ôn, không nên dùng làm điểm môn học.
7. **Vì sao không đưa cả chương cho LLM tóm tắt?** Chương 76 trang có gần 90 nghìn ký tự, vượt cửa sổ ngữ cảnh 4096 token đang dùng, và trên CPU sẽ mất rất lâu. TextRank xem hết mọi câu trong tích tắc rồi chỉ đưa cho LLM phần quan trọng.
8. **Vậy cần LLM làm gì, sao không lấy luôn câu TextRank chọn?** Lấy luôn cũng được, và đó là phương án dự phòng. Nhưng câu gốc thường dài, có từ nối với câu trước; LLM viết lại thành ý ngắn, đọc riêng vẫn hiểu.
9. **TextRank có luôn dừng không?** Nhóm cho chạy cố định 30 vòng nên luôn dừng. Hệ số 0,85 làm sai số giảm dần sau mỗi vòng, thử trên giáo trình thì điểm sau 30 vòng và sau 300 vòng gần như bằng nhau.
10. **Đang sinh mà giảng viên xoá bộ đó rồi tạo bộ khác thì sao?** SQLite cấp lại số của bộ vừa xoá cho bộ tạo sau, nên trùng số chưa chắc là cùng một bộ. Trước mỗi lần ghi, `_still_waiting` so cả số lẫn thời điểm tạo; khác thì luồng nền dừng, không ghi gì. Hàm này dùng `UPDATE` thay cho `SELECT` để giữ khoá ghi đến lúc commit, nên không ai chen vào giữa lúc kiểm tra và lúc ghi.
11. **Giao diện biết bộ ôn tập đã xong bằng cách nào?** Trình duyệt nhớ số và giờ tạo của bộ đang chờ, cứ 4 giây hỏi lại danh sách một lần, chỉ khi còn bộ đang chờ. So cả giờ tạo vì số của bộ đã xoá có thể được cấp lại. Cách này đơn giản hơn giữ một kết nối mở, và tải lại trang vẫn được báo.
12. **Vì sao máy chủ chấm lại mà không nhận điểm từ trình duyệt?** Điểm gửi từ trình duyệt thì ai cũng sửa được. Học viên chỉ gửi các lựa chọn; máy chủ ghép lại đúng bộ câu hỏi (cùng `seed` nên cùng thứ tự) rồi so đáp án.
13. **Giảng viên xoá một thẻ khi học viên đang làm thì sao?** Câu hỏi đã đổi nên không chấm được. Trình duyệt gửi kèm mã các thẻ lúc mở bài; khác với hiện tại thì máy chủ báo học viên tải lại trang. Số câu lưu kèm mỗi lần làm nên kết quả cũ vẫn đúng.
