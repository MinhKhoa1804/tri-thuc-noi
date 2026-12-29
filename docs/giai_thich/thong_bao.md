# Giải thích phần thông báo và giao việc (`notices`)

Mã nguồn: `backend/app/modules/notices/`, `frontend/src/pages/NoticesPage.jsx`. Đây là góp ý G-06.

## 1. Mô-đun làm gì
Quản trị viên hoặc giảng viên giao việc: tiêu đề, yêu cầu cụ thể, hạn hoàn thành, tệp đính kèm (không bắt buộc). Việc cần làm ngay thì đánh dấu **Khẩn**: có nhãn đỏ cạnh tiêu đề và nằm trên đầu danh sách của người nhận cho tới khi họ làm xong. Thông báo chỉ hiện trong ứng dụng, không gửi email.

| Tệp | Nhiệm vụ |
|---|---|
| `models.py` | Hai bảng: `notices` (nội dung) và `notice_recipients` (tình trạng từng người) |
| `service.py` | Ai gửi được cho ai, thứ tự hiện, đếm cho chuông, ghi tình trạng |
| `router.py` | API, kiểm tra dữ liệu bắt buộc, lưu tệp đính kèm |

## 2. Ai gửi được cho ai

| Vai trò | Gửi được cho |
|---|---|
| Hai loại quản trị viên | Mọi người, từng lớp (gồm cả giảng viên của lớp), từng người |
| Giảng viên | Học viên của lớp mình phụ trách: cả lớp hoặc từng người |
| Học viên | Không gửi |

Quy tắc nằm ở một chỗ, `allowed_people`. Danh sách để chọn trên giao diện và bước kiểm tra lúc gửi đều gọi hàm này, nên gọi thẳng API cũng không gửi được ra ngoài phạm vi. Người gửi và tài khoản đã khoá không nằm trong danh sách.

## 3. Danh sách người nhận chốt lúc gửi
Khi gửi, hệ thống đổi "lớp A, lớp B và 2 người" thành danh sách người cụ thể, mỗi người một dòng trong `notice_recipients`. Người thuộc cả hai lớp vẫn chỉ nhận một lần. Người vào lớp sau đó không nhận thông báo cũ, và người rời lớp vẫn còn việc đã giao. Cách này cũng cho phép ghi tình trạng riêng của từng người.

## 4. Thứ tự hiện
CSDL sắp xếp theo các khoá sau (`inbox`):

1. Khẩn **và chưa hoàn thành** đứng trước mọi tin khác.
2. Trong nhóm đó, hạn gần nhất đứng trước, kể cả việc đã quá hạn.
3. Các tin còn lại: mới gửi đứng trước.

Việc khẩn đã hoàn thành trở về nhóm 3 và nhãn chuyển sang màu xám. Nếu cứ để ở trên thì vài tuần sau đầu danh sách toàn việc đã xong, che mất việc còn phải làm.

Sắp xếp phải làm trong CSDL trước khi cắt trang. Nếu lấy 50 tin mới nhất rồi mới sắp xếp thì một việc khẩn gửi từ lâu sẽ nằm ở trang 2 và bị bỏ sót.

## 5. Ba mốc tình trạng
`read_at` (đã đọc), `received_at` (đã nhận), `done_at` (đã hoàn thành). Lưu thời điểm thay vì lưu đúng/sai, nên biết được ai làm lúc nào.

- Mở thông báo ra là ghi "đã đọc"; hai mốc sau người nhận tự bấm.
- Bấm thẳng "Đã hoàn thành" thì hai mốc trước cũng được ghi.
- Bấm lại thì giữ mốc của lần đầu.

Người gửi xem được từng người đang ở mốc nào, ai chưa xong đứng trước. Chỉ người gửi xem được bảng này, quản trị viên khác cũng không. Trang Thống kê, mục Việc đã giao, cho quản trị viên biết ai đã giao việc gì và bao nhiêu người đã xong, không kèm nội dung và tên người nhận.

## 6. Chuông
Giao diện hỏi `/api/notices/unread` 30 giây một lần, và ngay khi người dùng quay lại cửa sổ. Câu trả lời chỉ có hai con số nên rất nhẹ. Số trên chuông là tin chưa đọc; nền đỏ khi còn việc khẩn chưa xong.

## 7. Độ phức tạp
Với *n* người nhận của một thông báo và *m* thông báo của một người:

- Gửi: O(số người gửi được + n) để chọn người và ghi n dòng.
- Xem danh sách: O(m log m) để sắp xếp trong CSDL, trả về tối đa 50 tin.
- Đếm cho chuông: O(m), tìm theo chỉ mục trên cột `user_id`.
- Ghi tình trạng: O(log n), tìm theo khoá chính (thông báo, người).

## 8. Hạn chế
- Gửi rồi thì không sửa hay thu hồi được; vì vậy có bước xem lại trước khi gửi.
- Người nhận bấm nhầm "Đã hoàn thành" thì không tự bỏ được.
- "Đã hoàn thành" do người nhận tự báo, hệ thống không kiểm tra được.
- Tin mới có thể đến chậm tối đa 30 giây, và chỉ thấy khi đang mở ứng dụng.
- Chưa có khái niệm khoa/phòng, chỉ gửi theo lớp hoặc từng người.

## 9. Câu hỏi có thể gặp
**Vì sao không gửi email?** Nhóm chốt bỏ. Email cần tài khoản gửi thư và địa chỉ thật của người dùng, trong khi dữ liệu của nhóm là giả lập.

**Vì sao không dùng một cột "tình trạng" thay cho ba cột thời gian?** Ba cột cho biết cả thời điểm, và đếm được ngay bằng `count(cột)` vì hàm này bỏ qua ô trống.

**Giảng viên sửa mã lớp trong yêu cầu gửi lên máy chủ thì sao?** Máy chủ so với lớp giảng viên đó phụ trách, sai thì trả lỗi 422 và không gửi cho ai.

**Học viên đoán số hiệu để tải tệp đính kèm của lớp khác?** Máy chủ chỉ trả tệp cho người gửi và người nhận, người khác nhận 404 như thể thông báo không tồn tại.

**Tệp đính kèm có nằm trong bản sao lưu không?** Có. `core/backup.py` chép cả tệp được nhắc tới trong bảng `notices`.
