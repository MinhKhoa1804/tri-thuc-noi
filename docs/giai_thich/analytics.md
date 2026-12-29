# Giải thích mô-đun thống kê (`analytics`)

Người trình bày: Nguyễn Lê Minh Khoa. Mã nguồn: `backend/app/modules/analytics/`.

## 1. Số liệu lấy từ đâu
| Số liệu | Nguồn | Cách tính |
|---|---|---|
| Lượt truy cập theo ngày | bảng `access_logs` | Mỗi lần xem, tải tài liệu, tìm kiếm hoặc hỏi trợ lý ghi một dòng; đếm theo ngày |
| Số câu hỏi, tỉ lệ chưa trả lời được | bảng `qa_logs` | Đếm theo cột `found` |
| Tài liệu dùng nhiều | `access_logs` nối `documents` | Đếm lượt xem và lượt tải bằng một câu SQL có `GROUP BY` |
| Chủ đề hỏi nhiều | `qa_logs` | Gom câu hỏi theo cụm từ khoá chung (mục 3) |
| Kết quả ôn tập (`tracking.py`) | bảng `study_attempts` | Gom theo bộ rồi theo học viên, lấy lần làm tốt nhất |
| Việc đã giao (`tracking.py`) | bảng `notices`, `notice_recipients` | Đếm người đã đọc, đã xong bằng một câu SQL có `GROUP BY` |

## 2. Các quyết định thiết kế
| Quyết định | Lý do |
|---|---|
| Ngày tính theo giờ Việt Nam | CSDL lưu giờ UTC. Nếu đếm theo UTC, lượt truy cập lúc 6 giờ sáng bị tính vào hôm trước |
| Ngày không có ai truy cập vẫn trả về 0 | Nếu bỏ qua, biểu đồ nối thẳng hai ngày xa nhau và che mất chỗ trống |
| Chưa có câu hỏi nào thì tỉ lệ là `null` | Khác với 0, vốn có nghĩa là mọi câu đều trả lời được |
| Giảng viên chỉ thấy tên tài liệu và câu hỏi mình được xem | Dùng lại đúng quy tắc quyền của thư viện và trang Xem lại câu hỏi; các con số tổng thì tính toàn thư viện |
| Giảng viên chỉ thấy bộ mình tạo, việc mình giao; quản trị viên thấy tất cả | Điểm của học viên là thông tin riêng, chỉ người dạy và người quản lý cần biết |
| Tài liệu mở cho mọi học viên thì giảng viên chỉ thấy người *chưa làm* trong lớp mình | Không để giảng viên có danh sách học viên cả trường. Người đã làm bộ của giảng viên đó thì luôn hiện |
| Quản trị viên không thấy tên từng người nhận của việc do người khác giao | Giữ quy tắc của phần Thông báo: chỉ người gửi xem được bảng đó |

## 3. Gom chủ đề (`topics.py`)
Thuật toán tham lam, giống bài toán phủ tập hợp:
1. Tách từ từng câu hỏi, cắt tại các từ dừng ("là gì", "thế nào", "thuật toán"...), lấy mọi cụm 2 đến 4 âm tiết liền nhau và các từ một âm tiết như "tệp", "SQL".
2. Điểm mỗi cụm = số câu hỏi khác nhau chứa cụm × số âm tiết. Cụm cao điểm nhất thành một chủ đề.
3. Lấy các câu đó ra rồi lặp lại với phần còn lại, tới khi không còn cụm nào có từ 2 câu.
4. Câu còn sót nhưng được hỏi nhiều lần thì chính nó là một chủ đề.

**Ví dụ:** "Ngăn xếp là gì?", "ngan xep dung de lam gi" và "Cách cài đặt ngăn xếp?" cùng chứa khoá `ngan xep` nên thành chủ đề "Ngăn xếp" có 3 câu.

**Độ phức tạp:** n câu hỏi, c cụm dùng chung, k chủ đề: lập bảng O(n), chọn O(k·c). Bước chậm nhất là tách từ nên kết quả được nhớ lại: 3000 câu mất khoảng 2 đến 5 giây lần đầu, dưới 0,2 giây các lần sau.

**Vì sao không gom bằng vector nhúng?** Đã đo cả hai cách trên ba bộ câu hỏi tự soạn, có gán nhãn chủ đề. Với mỗi cặp câu, xét xem thuật toán có xếp chung hay không:

| Bộ câu hỏi | Từ khoá: chính xác / phủ / F1 | Vector, F1 ở ngưỡng tốt nhất |
|---|---|---|
| 1 (32 câu, dùng để chỉnh) | 1,00 / 0,65 / 0,79 | 0,61 |
| 2 (29 câu, dùng để chỉnh cách chấm điểm) | 0,64 / 0,62 / 0,63 | 0,49 |
| 3 (30 câu, chỉ dùng để kiểm tra) | 1,00 / 0,85 / 0,92 | 0,61 |

Mô hình E5 cho điểm tương đồng của mọi câu hỏi khá sát nhau, nên ngưỡng thấp thì trộn lẫn chủ đề, ngưỡng cao thì xé vụn. Cách từ khoá còn cho sẵn tên chủ đề và giải thích được vì sao hai câu chung nhóm. Ba bộ câu hỏi đều nhỏ và tự soạn, cần đo lại khi có câu hỏi thật.

## 4. Câu hỏi vấn đáp có thể gặp
1. **Vì sao nhân với số âm tiết?** Chỉ đếm số câu thì cụm ngắn luôn thắng vì cụm dài chứa cụm ngắn: "danh sách" lấn "danh sách liên kết".
2. **Vì sao câu lặp lại chỉ tính một lần khi chọn chủ đề?** Nếu không, một câu được hỏi 5 lần sẽ tự lập chủ đề từ cụm dài nhất của nó, ví dụ "quy tính giai thừa". Số câu hiển thị thì vẫn đếm đủ.
3. **Vì sao câu không dấu không được tự lập chủ đề?** Mất dấu thì "de" là "để" hay "đệ", không lọc được từ dừng, nên chỉ cho nhập vào chủ đề đã có trong câu có dấu.
4. **Vì sao gom ngày bằng Python mà không bằng SQL?** Hàm đổi múi giờ của SQLite và PostgreSQL khác nhau. Làm bằng Python thì chạy được trên cả hai.
5. **Hạn chế?**
   - Không biết từ đồng nghĩa: "Quicksort" và "sắp xếp nhanh" là hai chủ đề.
   - Hai chủ đề có chung một từ có thể bị gộp: ở bộ 2, "cây nhị phân" và "tìm kiếm nhị phân" thành "Nhị phân".
   - Lọc theo học phần chỉ tính những câu mà người hỏi có chọn học phần đó.
   - Đọc nhật ký vào bộ nhớ rồi mới đếm, nên khi có hàng triệu lượt truy cập thì phải đổi sang bảng tổng hợp theo ngày.
6. **Danh sách "chưa làm" lấy từ đâu?** Từ quy tắc quyền của thư viện, hỏi theo chiều ngược lại: thay vì "người này xem được tài liệu nào" thì hỏi "tài liệu này những học viên nào xem được" (`students_who_can_view`). Có kiểm thử so hai chiều với nhau để chúng không lệch.
7. **Vì sao lấy lần làm tốt nhất?** Mục đích là ôn tới khi thuộc, nên làm lại nhiều lần là tốt, không trừ điểm. Số lần làm vẫn hiện bên cạnh.
