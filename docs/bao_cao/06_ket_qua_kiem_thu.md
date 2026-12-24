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

Bộ kiểm thử viết bằng `pytest`, gồm 251 trường hợp, tất cả đều đạt (chạy ngày 25/12/2026). Mô hình ngôn ngữ được thay bằng bản giả nên kiểm thử chạy nhanh và cho kết quả ổn định.

| Nhóm | Số trường hợp | Kiểm tra |
|---|---|---|
| Đọc tệp và thư viện | 65 | Ba định dạng, trang scan, phông cũ, tải lên, phiên bản, phân quyền |
| Tìm kiếm qua API, chia đoạn, vector, tiếng Việt, ôn tập | 84 | Tìm không dấu, lọc theo quyền, đồng bộ chỉ mục, TextRank |
| BM25, trợ lý, tài khoản, quản trị, thống kê, sao lưu | 102 | Công thức BM25 tính tay, dẫn nguồn, từ chối, quyền từng vai trò, nhập Excel, phục hồi dữ liệu |

## 3. Chất lượng tìm kiếm

Trang đúng đứng đầu ở 27/30 truy vấn (90%) và nằm trong 3 kết quả đầu ở cả 30 truy vấn. Chi tiết ở phần [Tìm kiếm](02_tim_kiem.md).

## 4. Chất lượng trợ lý

| | Lần 1: trước khi sửa | Lần 2 | Lần 3: bản hiện tại | 20 câu kiểm tra |
|---|---|---|---|---|
| Trả lời đúng, câu có trong học liệu | 27/45 (60%) | 30/45 (67%) | 31/45 (69%) | 11/16 (69%) |
| Dẫn đúng nguồn | 38/45 (84%) | 41/45 (91%) | 40/45 (89%) | 14/16 (88%) |
| Từ chối đúng, câu ngoài học liệu | 4/5 | 4/5 | 4/5 | 4/4 |
| Tổng số câu đúng | 31/50 (62%) | 34/50 (68%) | 35/50 (70%) | 15/20 (75%) |
| Thời gian mỗi câu, trung vị | 69 giây | 40 giây | 39 giây | 39 giây |

Phân tích và các kiểu sai còn lại ở phần [Trợ lý](03_tro_ly.md).

## 5. Độ tin cậy của số liệu

- Câu hỏi và đáp án do nhóm soạn với sự hỗ trợ của AI, từ chính học liệu, nên từ ngữ gần với tài liệu hơn câu hỏi thật của học viên. Kết quả thực tế có thể thấp hơn.
- Điểm đúng, sai của câu trả lời do Claude Code đọc và chấm theo đáp án đã chốt. **Nhóm cần đọc lại các tệp `ket_qua_*.csv` trước khi nộp.**
- Bộ đo nhỏ: với 45 câu, chênh lệch vài câu chưa đủ để kết luận cách nào tốt hơn. Cùng một câu hỏi, mô hình có lúc trả lời khác nhau giữa hai lần chạy.
- Thời gian đo trên máy i7-7600U, 16 GB RAM, không có card đồ hoạ.
