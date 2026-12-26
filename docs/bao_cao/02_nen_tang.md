# Lựa chọn nền tảng và công nghệ

## 1. Vì sao làm ứng dụng web

| Tiêu chí | Web | Ứng dụng máy tính | Ứng dụng di động |
|---|---|---|---|
| Cài đặt phía người dùng | Không cần | Phải cài từng máy | Phải cài, phân phối qua kho ứng dụng |
| Dùng trên máy tính và điện thoại | Có | Không | Hạn chế trên máy tính |
| Cập nhật phiên bản | Một lần trên máy chủ | Từng máy | Từng máy |
| Xử lý nặng (OCR, mô hình AI) | Ở máy chủ | Phụ thuộc máy người dùng | Không phù hợp |

Học liệu cần quản lý tập trung và mô hình AI cần máy đủ mạnh, nên xử lý ở máy chủ là hợp lý. Người dùng chỉ cần trình duyệt.

## 2. Các thành phần và lý do chọn

| Thành phần | Lựa chọn | Lý do | Phương án khác đã cân nhắc |
|---|---|---|---|
| Ngôn ngữ phía máy chủ | Python 3.12 | Có sẵn thư viện đọc PDF, OCR, tách từ tiếng Việt và mô hình nhúng | Java, C#: chạy nhanh hơn nhưng thiếu thư viện tiếng Việt |
| Khung web | FastAPI | Kiểm tra dữ liệu vào theo khai báo kiểu; tự sinh trang tài liệu API | Django: nhiều phần có sẵn mà dự án không dùng tới |
| Truy cập CSDL | SQLAlchemy 2 | Viết truy vấn bằng Python, tự chống chèn mã SQL | Viết SQL trực tiếp |
| CSDL | SQLite | Một tệp, không cần cài máy chủ riêng, sao lưu khi đang chạy được | PostgreSQL: hợp khi nhiều người ghi cùng lúc |
| Giao diện | React 18, Vite | Chia màn hình thành thành phần dùng lại được | HTML sinh từ máy chủ: khó làm trang hỏi đáp và trang đọc |
| Đọc PDF | PyMuPDF | Nhanh, cho biết toạ độ từng chữ để khôi phục dấu cách và thứ tự đọc | pypdf: không đủ thông tin toạ độ |
| Nhận dạng chữ | Tesseract, gói `vie` | Miễn phí, chạy tại chỗ, có tiếng Việt | Dịch vụ OCR đám mây: phải gửi tài liệu ra ngoài |
| Tách từ | underthesea | Mở, làm riêng cho tiếng Việt | Tách theo khoảng trắng: mất từ ghép |
| Mô hình nhúng | multilingual-e5-small | Có tiếng Việt, đọc được 512 token, chạy bằng CPU | MiniLM: chỉ đọc 128 token đầu, trong khi một đoạn 800 ký tự dài 210–240 token |
| Mô hình ngôn ngữ | qwen2.5:3b qua Ollama | Hiểu tiếng Việt, nặng khoảng 1,9 GB, chạy được trên máy không có card đồ hoạ | Mô hình lớn hơn: chính xác hơn nhưng quá chậm trên máy hiện có |

## 3. Phần dùng sẵn và phần tự viết

Đề bài yêu cầu phần xử lý cốt lõi phải tự viết. Ranh giới như sau:

| Việc | Dùng thư viện | Tự viết |
|---|---|---|
| Đọc tệp | Mở tệp, vẽ trang thành ảnh, nhận dạng chữ trong ảnh | Phát hiện trang scan và phông cũ, khôi phục dấu cách, thứ tự đọc, làm sạch |
| Tiếng Việt | Mô hình tách từ | Chuẩn hoá Unicode, vị trí dấu thanh, bỏ dấu |
| Tìm kiếm | Không | Chỉ mục ngược, BM25, đoạn trích, lưu và đồng bộ chỉ mục |
| Tìm theo nghĩa | Mô hình nhúng; phép nhân ma trận của NumPy | Chia đoạn, kho vector, chọn k đoạn gần nhất, trộn hạng |
| Trợ lý | Mô hình ngôn ngữ | Dựng prompt, chọn nguồn, bốn bước chống bịa |
| Ôn tập | Mô hình ngôn ngữ | Chia mục, TextRank, kiểm tra căn cứ, ghép trắc nghiệm |
| Thống kê | Vẽ biểu đồ (Recharts) | Gom câu hỏi thành chủ đề |

Dự án không dùng thư viện BM25, cơ sở dữ liệu vector, hay khung dựng sẵn cho RAG.

## 4. Cấu hình máy và triển khai

| Hạng mục | Cấu hình đã chạy thử |
|---|---|
| Bộ xử lý | Intel Core i7-7600U, 2 nhân 4 luồng |
| Bộ nhớ | 16 GB |
| Card đồ hoạ | Không có |
| Hệ điều hành | Windows 10 |
| Dung lượng mô hình | Khoảng 490 MB (nhúng) và 1,9 GB (ngôn ngữ) |

Hệ thống có ba cách triển khai:

- **Bản đầy đủ** chạy trên máy cá nhân hoặc máy chủ nội bộ theo `README.md`: máy chủ ở cổng 8000, giao diện ở cổng 5173, Ollama ở cổng 11434.
- **Bản cho người dùng ở xa** chạy trên một máy của nhóm. Máy chủ phục vụ luôn giao diện ở cổng 8000 và chỉ nghe trên chính máy đó; Tailscale Funnel tạo đường link HTTPS chuyển về cổng này. Trước khi mở, tập lệnh kiểm tra không còn tài khoản nào dùng mật khẩu mẫu. Cách dùng ở `docs/MAY_CHU.md`.
- **Bản xem thử giao diện** đặt ở https://trithucnoit07.onrender.com, chỉ có giao diện và dữ liệu giả, vì gói miễn phí không đủ bộ nhớ để chạy mô hình AI. Bản này không có máy chủ thật phía sau.
