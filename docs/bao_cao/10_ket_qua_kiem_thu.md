# Dữ liệu thử nghiệm và kết quả kiểm thử

## 1. Dữ liệu thử nghiệm

| Bộ dữ liệu | Nội dung | Nguồn |
|---|---|---|
| Tài khoản | 24 người dùng, 3 lớp, 3 học phần, 10 chương | Giả lập, sinh bằng `scripts/seed.py` |
| Học liệu | 18 tệp, 456 trang: 11 PDF có chữ, 2 PDF scan, 3 DOCX, 2 PPTX | 17 bài Wikipedia tiếng Việt (CC BY-SA 4.0) và sách *Hướng dẫn lập trình C* của Beej (CC BY-NC-ND 3.0) |
| Truy vấn tìm kiếm | 30 truy vấn, 15 có dấu và 15 không dấu, kèm trang đúng | Soạn từ học liệu |
| Câu hỏi cho trợ lý | 50 câu, trong đó 5 câu học liệu không trả lời được | Soạn từ học liệu |
| Câu kiểm tra | 20 câu, trong đó 4 câu học liệu không trả lời được; chưa dùng để chỉnh trợ lý | Soạn từ học liệu |

Mọi đáp án và trang đúng được chốt trước khi chạy đo. Cách tạo lại dữ liệu ghi ở `backend/data/seed/README.md`.

## 2. Kiểm thử tự động

Bộ kiểm thử viết bằng `pytest`, gồm 400 trường hợp, tất cả đều đạt (chạy ngày 29/12/2026). Mô hình ngôn ngữ được thay bằng bản giả nên kiểm thử chạy nhanh và cho kết quả ổn định.

| Tệp kiểm thử | Số trường hợp | Kiểm tra |
|---|---|---|
| `test_ingest` | 35 | Ba định dạng, trang scan, phông cũ, dấu cách bị mất, xử lý lại khi bị ngắt |
| `test_vn_text` | 9 | Chuẩn hoá Unicode, vị trí dấu thanh, bỏ dấu, tách từ |
| `test_bm25`, `test_search` | 30 | Công thức tính tay, không dấu, đoạn trích, lọc quyền, dựng lại chỉ mục |
| `test_chunking`, `test_rag_index` | 21 | Chia đoạn, tìm vector, đồng bộ kho vector |
| `test_ask` | 29 | Trộn hạng, đánh số nguồn, từ chối, lọc câu không căn cứ, quyền xem nhật ký |
| `test_ask_stream` | 31 | Chỉ hiện câu đã kiểm tra, lịch sử riêng từng người, rút quyền, rời trang giữa chừng, gợi ý |
| `test_study` | 31 | Chia mục, TextRank, kiểm tra thẻ, ghép trắc nghiệm, bộ bị xoá khi đang sinh |
| `test_library` | 36 | Tải lên, phiên bản, quyền xem và tải, tệp giả định dạng, cảnh báo tệp trùng |
| `test_auth`, `test_admin`, `test_roster` | 32 | Đăng nhập, token giả, khoá tài khoản, nhập Excel |
| `test_profile` | 9 | Chỉ sửa được hồ sơ của mình, dữ liệu nhập sai bị từ chối |
| `test_co_admin` | 14 | Đồng quản trị viên không động được tới quản trị viên khác, chuyển quyền tối cao |
| `test_public_server` | 12 | Chặn dò mật khẩu, phục vụ giao diện, đổi mật khẩu mẫu |
| `test_password_confirm` | 11 | Giới hạn lần thử khi đổi mật khẩu và chuyển quyền, đặt lại mật khẩu quản trị viên |
| `test_field_labels` | 3 | Báo lỗi nhập liệu bằng tên ô tiếng Việt |
| `test_notices` | 21 | Ai gửi được cho ai, việc khẩn lên đầu, tình trạng từng người nhận |
| `test_analytics` | 16 | Đếm theo ngày, gom chủ đề |
| `test_tracking` | 12 | Chấm và lưu trắc nghiệm, ai đã làm, ai đã giao việc, ai được xem |
| `test_backup` | 23 | Phục hồi đúng trạng thái cũ, bản sao lưu hỏng bị từ chối |
| `test_robustness` | 25 | Số quá lớn, ký tự hỏng, hai yêu cầu cùng lúc, câu hỏi không có chữ, chuyển sang máy khác |

Một số trường hợp tiêu biểu:

| Tình huống | Kết quả mong đợi |
|---|---|
| Học viên hỏi trợ lý về nội dung nằm trong tài liệu riêng tư | Trợ lý không dùng tới tài liệu đó |
| Tải tệp có tên chứa `../` | Tệp vẫn nằm trong thư mục lưu trữ |
| Máy chủ tắt khi đang OCR | Lần khởi động sau tự làm tiếp |
| Mô hình nêu số nguồn không tồn tại | Số đó bị bỏ; không còn nguồn nào thì từ chối |
| Tìm kiếm trong lúc luồng khác đang sửa chỉ mục | Không lỗi, kết quả hợp lệ |
| Phục hồi từ tệp sao lưu bị cắt cụt | Bị từ chối, dữ liệu hiện tại không đổi |
| Sao lưu khi máy chủ đang ghi | Bản sao lưu nhất quán |

## 3. Chất lượng tìm kiếm

Trang đúng đứng đầu ở 27/30 truy vấn (90%) và nằm trong 3 kết quả đầu ở cả 30 truy vấn. Chi tiết ở [Chương 5](05_tim_kiem.md); danh sách truy vấn ở `backend/data/seed/truy_van.csv`.

## 4. Chất lượng trợ lý

Bản hiện tại, chấm tay từng câu:

| | 50 câu hỏi mẫu | 20 câu kiểm tra |
|---|---|---|
| Trả lời đúng, câu có trong học liệu | 31/45 (69%) | 11/16 (69%) |
| Dẫn đúng nguồn | 40/45 (89%) | 14/16 (88%) |
| Từ chối đúng, câu ngoài học liệu | 4/5 | 4/4 |
| Thời gian mỗi câu, trung vị | 39 giây | 39 giây |

So sánh ba lần đo và các kiểu sai còn lại ở [Chương 6](06_tro_ly.md).

## 5. Độ tin cậy của số liệu

- Câu hỏi và đáp án do nhóm soạn với sự hỗ trợ của AI, từ chính học liệu, nên từ ngữ gần với tài liệu hơn câu hỏi thật của học viên. Kết quả thực tế có thể thấp hơn.
- Điểm đúng, sai của câu trả lời do Claude Code đọc và chấm theo đáp án đã chốt. Mọi câu trả lời, điểm và lý do chấm được lưu trong `backend/data/seed/` để người khác kiểm tra lại.
- Bộ đo nhỏ: với 45 câu, chênh lệch vài câu chưa đủ để kết luận cách nào tốt hơn. Cùng một câu hỏi, mô hình có lúc trả lời khác nhau giữa hai lần chạy.
- Thời gian đo trên máy i7-7600U, 16 GB RAM, không có card đồ hoạ.
