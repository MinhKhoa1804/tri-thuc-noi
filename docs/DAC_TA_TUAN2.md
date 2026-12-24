# Đặc tả chức năng và thiết kế — Mốc 1 (Tuần 2)

**Đề tài:** Nghiên cứu, xây dựng thư viện học liệu số và trợ lý hỏi đáp học tập phục vụ chuyển đổi số trong đào tạo
**Nhóm 3:** Nguyễn Lê Minh Khoa (nhóm trưởng), Ngô Đức Hải, Trần Vũ Hưng, Nguyễn Đức Anh

> Bản nháp do Claude Code soạn từ đề bài. Nhóm cần đọc lại, chỉnh sửa và thống nhất trước khi nộp.

## 1. Bài toán và người dùng
Học liệu của các học phần đang nằm rải rác (email, nhóm chat, máy cá nhân). Hệ thống gom học liệu về một nơi, phân quyền theo vai trò và lớp, và cho tìm kiếm toàn văn tiếng Việt. Ngoài ra có trợ lý trả lời câu hỏi của học viên chỉ dựa trên chính học liệu đó, luôn kèm nguồn.

| Vai trò | Nhu cầu chính |
|---|---|
| Học viên | Tìm và đọc học liệu của lớp mình; hỏi trợ lý ngoài giờ |
| Giảng viên | Tải lên và quản lý phiên bản học liệu; phân quyền; xem câu hỏi của học viên, đánh dấu câu trả lời sai; xem thống kê |
| Quản trị | Quản lý người dùng, lớp, học phần |

## 2. Chức năng
| Mã | Chức năng | Mô tả | Phụ trách |
|---|---|---|---|
| F1 | Quản lý học liệu | Học phần → chương → tài liệu (tác giả, loại, căn cứ được phép dùng), nhiều phiên bản; quyền xem/tải theo vai trò hoặc lớp | Khoa |
| F2 | Tải lên và trích xuất | PDF/DOCX/PPTX; trích văn bản theo trang; tự phát hiện trang scan và chạy OCR tiếng Việt | Hải |
| F3 | Tìm kiếm toàn văn | Có dấu hoặc không dấu; xếp hạng BM25; snippet tô từ khoá kèm số trang; chỉ trong tài liệu được phép xem | Hưng |
| F4 | Trợ lý RAG | Truy hồi đoạn liên quan → LLM sinh câu trả lời; mọi ý đều dẫn nguồn (tài liệu, trang); dưới ngưỡng liên quan thì trả lời "học liệu không có thông tin" | Đức Anh |
| F5 | Phản hồi của giảng viên | Xem nhật ký hỏi đáp, đánh dấu sai, ghi câu trả lời đúng (dùng để cải thiện và đánh giá) | Đức Anh |
| F6 | Thống kê | Lượt truy cập theo ngày, tài liệu dùng nhiều, chủ đề hỏi nhiều | Khoa |
| F7 | Phân quyền và nhật ký | JWT; ba vai trò; nhật ký truy cập | Khoa |
| N1* | LLM cục bộ | Ollama, không gửi học liệu ra ngoài | Đức Anh |
| N2* | Câu hỏi ôn tập, flashcard, tóm tắt theo chương | | Đức Anh, Hải |
| N3* | Đánh giá trên 50 câu hỏi mẫu | Tỉ lệ trả lời đúng, tỉ lệ đúng nguồn | Cả nhóm |

(*) Chức năng nâng cao.

## 3. Kiến trúc và sơ đồ mô-đun
```
            React (Vite)  ──HTTP/JSON──►  FastAPI
                                           │
   ┌──────────────┬──────────────┬─────────┴────┬──────────────┬─────────────┐
   auth           library        ingest         search         rag           analytics
   (JWT, quyền)   (học liệu,     (trích xuất,   (chỉ mục ngược, (chunking,    (thống kê)
                  phiên bản)     OCR, vn_text)  BM25)          vector, LLM)
                     │              │  ▲             ▲  │            ▲  │
                     └─ tệp ──────► │  └─ vn_text ───┘  │            │  └─► Ollama
                                    └── list[Page] ─────┴──► chunk ──┘
   SQLite/PostgreSQL: users, courses, documents, versions, page_texts, qa_logs, access_logs
   Thư mục data/: tệp gốc, chỉ mục BM25, ma trận vector
```

**Luồng tải lên:** library lưu tệp và tạo version (`pending`) → ingest trích xuất và OCR, ghi `page_texts` → search lập chỉ mục BM25 → rag chia chunk và nhúng vector → version chuyển sang `ready`.

**Luồng hỏi đáp:** tính tập phiên bản người hỏi được xem → nhúng câu hỏi → top-k chunk (cosine, có thể kết hợp BM25) → nếu điểm cao nhất dưới ngưỡng thì trả lời "không có thông tin" → ngược lại dựng prompt có các đoạn đánh số → LLM → ánh xạ `[n]` sang nguồn → ghi QaLog.

## 4. Thiết kế dữ liệu
Chi tiết ở `backend/app/modules/*/models.py`.

| Bảng | Trường chính |
|---|---|
| users | id, username, password_hash, full_name, role |
| class_groups, class_members | lớp và thành viên lớp |
| courses, chapters | học phần, chương (có thứ tự) |
| documents | course_id, chapter_id, title, author, kind, license_note, current_version_id |
| document_versions | document_id, version_no, file_path, file_type, sha256, status, error |
| document_access | document_id, role hoặc class_id, can_view, can_download |
| page_texts | version_id, page_no, text, from_ocr |
| qa_logs | user_id, question, answer, found, citations (JSON), flagged_wrong, corrected_answer |
| access_logs | user_id, action, document_id, query, created_at |

## 5. Cấu trúc dữ liệu và thuật toán cốt lõi (nhóm tự viết)
| Thành phần | Cấu trúc dữ liệu / thuật toán | Độ phức tạp dự kiến |
|---|---|---|
| Chuẩn hoá tiếng Việt | Unicode NFC, bảng ánh xạ bỏ dấu | O(n) theo độ dài văn bản |
| Chỉ mục ngược | `dict[term → list[(page_id, tf)]]` + độ dài trang; hai bộ term (có dấu và không dấu) | Thêm trang: O(số token) |
| BM25 | Duyệt posting của các term trong truy vấn, cộng điểm vào bảng băm, chọn top-k bằng heap | O(Σ độ dài posting + m·log k) |
| Snippet | Tìm vị trí khớp đầu tiên, cửa sổ trượt quanh vị trí đó | O(độ dài trang) |
| Chunking | Tách câu, gom tham lam tới `size` ký tự, chồng lấn `overlap` | O(n) |
| Tìm vector | Ma trận N×d đã chuẩn hoá L2; cosine = tích vô hướng; chọn top-k bằng `argpartition` | O(N·d) |
| Truy hồi lai (tuỳ chọn) | Reciprocal Rank Fusion giữa BM25 và vector | O(k) |

## 6. Phân công
| Thành viên | Mô-đun | Mốc tuần 5 |
|---|---|---|
| Khoa | auth, library, analytics, tích hợp, triển khai | Đăng nhập, CRUD học liệu, tải lên, phân quyền |
| Hải | ingest | Trích xuất 3 định dạng, OCR, `vn_text` |
| Hưng | search | BM25 chạy trên dữ liệu thật, tìm không dấu |
| Đức Anh | rag | Hỏi đáp có dẫn nguồn với Ollama |

## 7. Kiểm thử
- Unit test cho mọi hàm cốt lõi (`backend/tests/`).
- Bộ dữ liệu thử nghiệm: 10–20 học liệu công khai (giáo trình mở, slide công khai) cùng người dùng giả.
- Bộ 50 câu hỏi có đáp án và trang nguồn để đo chất lượng trợ lý.

## 8. Công nghệ và lý do chọn
- **Python + FastAPI:** hệ sinh thái mạnh cho xử lý văn bản, OCR và AI; tự sinh tài liệu API.
- **React + Vite:** giao diện web đáp ứng, nhanh.
- **SQLite/PostgreSQL:** CSDL quan hệ, dễ sao lưu và khôi phục.
- **Ollama:** chạy LLM cục bộ, học liệu không bị gửi ra ngoài.
