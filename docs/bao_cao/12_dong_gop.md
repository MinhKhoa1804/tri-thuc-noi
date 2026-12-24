# Phân công và tự đánh giá đóng góp

> CẦN ĐIỀN: các ô có dấu [...] phải do từng thành viên tự điền theo đúng việc đã làm. Xoá dòng này trước khi nộp.

## 1. Phân công trình bày

| Thành viên | Mô-đun phụ trách | Chương |
|---|---|---|
| Nguyễn Lê Minh Khoa (nhóm trưởng) | `auth`, `library`, `analytics`, sao lưu, triển khai | 3, 8, 9 |
| Ngô Đức Hải | `ingest`: đọc tệp, OCR, tiếng Việt | 4 |
| Trần Vũ Hưng | `search`: chỉ mục ngược, BM25 | 5 |
| Nguyễn Đức Anh | `rag`, `study`: trợ lý, ôn tập | 6, 7 |

## 2. Bảng tự đánh giá đóng góp

| Thành viên | Việc đã làm | Tự đánh giá mức đóng góp | Ký tên |
|---|---|---|---|
| Nguyễn Lê Minh Khoa | [...] | [...] | |
| Ngô Đức Hải | [...] | [...] | |
| Trần Vũ Hưng | [...] | [...] | |
| Nguyễn Đức Anh | [...] | [...] | |

## 3. Công cụ AI đã dùng

Theo quy định của đề, nhóm ghi nhận việc dùng công cụ AI như sau. Nhật ký chi tiết theo từng việc nằm ở `docs/AI_USAGE.md`.

| Công cụ | Dùng cho |
|---|---|
| Claude Code | Thiết kế kiến trúc; viết mã máy chủ, thuật toán, kiểm thử; soạn và chấm bộ câu hỏi đánh giá; soạn tài liệu giải thích và bản nháp báo cáo |
| Antigravity | Viết phần lớn giao diện ban đầu và tập lệnh sinh dữ liệu giả; Claude Code kiểm tra lại và sửa |

Các mô hình AI chạy bên trong sản phẩm (qwen2.5:3b, multilingual-e5-small) là thành phần của hệ thống, trình bày ở Chương 2 và 6.

# Tài liệu tham khảo

## 1. Thuật toán

1. S. Robertson, H. Zaragoza. *The Probabilistic Relevance Framework: BM25 and Beyond*. Foundations and Trends in Information Retrieval, 3(4), 2009.
2. G. V. Cormack, C. L. A. Clarke, S. Büttcher. *Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods*. SIGIR, 2009.
3. R. Mihalcea, P. Tarau. *TextRank: Bringing Order into Texts*. EMNLP, 2004.
4. P. Lewis và cộng sự. *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*. NeurIPS, 2020.
5. L. Wang và cộng sự. *Multilingual E5 Text Embeddings: A Technical Report*. arXiv:2402.05672, 2024.
6. C. D. Manning, P. Raghavan, H. Schütze. *Introduction to Information Retrieval*. Cambridge University Press, 2008.

## 2. Thư viện và mô hình

| Tên | Dùng cho | Địa chỉ |
|---|---|---|
| FastAPI | Khung web | https://fastapi.tiangolo.com |
| SQLAlchemy | Truy cập CSDL | https://www.sqlalchemy.org |
| PyMuPDF | Đọc PDF | https://pymupdf.readthedocs.io |
| python-docx, python-pptx, openpyxl | Đọc tệp Office | https://pypi.org |
| Tesseract OCR | Nhận dạng chữ | https://github.com/tesseract-ocr/tesseract |
| underthesea | Tách từ tiếng Việt | https://github.com/undertheseanlp/underthesea |
| sentence-transformers | Chạy mô hình nhúng | https://www.sbert.net |
| multilingual-e5-small | Mô hình nhúng | https://huggingface.co/intfloat/multilingual-e5-small |
| Ollama, Qwen2.5 | Chạy mô hình ngôn ngữ | https://ollama.com |
| React, Vite, Recharts | Giao diện, biểu đồ | https://react.dev |

## 3. Học liệu thử nghiệm

Danh sách 18 học liệu kèm nguồn và giấy phép ở Phụ lục A.
