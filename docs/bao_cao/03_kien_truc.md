# Kiến trúc hệ thống và thiết kế dữ liệu

## 1. Kiến trúc tổng thể

```
        Trình duyệt: React
               |  HTTP, JSON, token đăng nhập
               v
        Máy chủ: FastAPI
  +--------+---------+--------+--------+------+-------+-----------+
  |  auth  | library | ingest | search | rag  | study | analytics |
  +--------+---------+--------+--------+------+-------+-----------+
      |         |         |        |       |       |
      v         v         v        v       v       v
   CSDL SQLite, tệp gốc trên đĩa   Chỉ mục BM25,   Ollama
   (dữ liệu gốc)                   kho vector      (mô hình ngôn ngữ)
                                   (dựng lại được)
```

Hệ thống có ba tầng: giao diện chỉ hiển thị và gọi API; máy chủ chứa mọi quy tắc; dữ liệu nằm trong CSDL và thư mục tệp. Mô hình ngôn ngữ chạy ở một tiến trình riêng, nên khi nó dừng thì thư viện và tìm kiếm vẫn hoạt động.

## 2. Các mô-đun

| Mô-đun | Nhiệm vụ | Người trình bày |
|---|---|---|
| `auth` | Đăng nhập, vai trò, quản trị tài khoản và lớp, nhập danh sách từ Excel | Nguyễn Lê Minh Khoa |
| `library` | Học phần, chương, tài liệu, phiên bản, quyền xem và tải | Nguyễn Lê Minh Khoa |
| `ingest` | Đọc tệp, OCR, xử lý tiếng Việt | Ngô Đức Hải |
| `search` | Chỉ mục ngược, BM25, đoạn trích | Trần Vũ Hưng |
| `rag` | Chia đoạn, kho vector, trợ lý hỏi đáp, nhật ký hỏi đáp | Nguyễn Đức Anh |
| `study` | Tóm tắt, thẻ ghi nhớ, trắc nghiệm | Nguyễn Đức Anh |
| `analytics` | Thống kê, gom chủ đề câu hỏi | Nguyễn Lê Minh Khoa |

Mỗi mô-đun chia tệp theo cùng một cách, nên biết một mô-đun là tìm được đường trong các mô-đun khác:

| Tệp | Nhiệm vụ |
|---|---|
| `router.py` | Nhận yêu cầu, trả kết quả; không chứa quy tắc |
| `service.py` | Quy tắc nghiệp vụ, đọc và ghi CSDL |
| `models.py` | Các bảng |
| Tệp thuật toán (`bm25.py`, `chunking.py`...) | Thuật toán thuần, không đụng CSDL nên kiểm thử riêng được |

## 3. Hợp đồng dữ liệu giữa các mô-đun

Các mô-đun trao đổi dữ liệu văn bản, kết quả tìm kiếm và câu trả lời qua các kiểu khai báo trong `backend/app/contracts.py`:

| Kiểu | Trường | Nơi tạo → nơi dùng |
|---|---|---|
| `Page` | version_id, page_no, text, from_ocr | ingest → search, rag, study |
| `Chunk` | chunk_id, version_id, page_no, text | chia đoạn → kho vector, trợ lý |
| `SearchHit` | version_id, document_title, page_no, score, snippet | search → giao diện |
| `Citation` | version_id, document_title, page_no, quote | rag → giao diện, nhật ký |
| `Answer` | question, text, found, citations | rag → giao diện |

Số trang (`page_no`) đi xuyên suốt từ lúc đọc tệp tới lúc hiện câu trả lời. Đây là lý do hệ thống dẫn nguồn được tới từng trang: không bước nào ghép chữ của hai trang vào nhau.

## 4. Hai luồng xử lý chính

### 4.1. Tải học liệu lên

```
giảng viên tải tệp
  -> kiểm tra định dạng, ghi đĩa, tính SHA-256
  -> tạo phiên bản, trạng thái "pending", trả lời ngay cho giảng viên
luồng nền:
  -> "processing": đọc từng trang, OCR trang scan, làm sạch
  -> ghi văn bản vào page_texts
  -> thêm vào chỉ mục BM25 và kho vector
  -> "ready": từ lúc này người học mới tìm và hỏi được
  (lỗi ở bước nào thì chuyển "failed" kèm lý do)
```

Trạng thái nằm trong CSDL nên bảng phiên bản cũng là hàng đợi công việc. Máy chủ bị tắt giữa chừng thì lần khởi động sau tự làm tiếp. Khi tải phiên bản mới, bản cũ vẫn phục vụ cho tới khi bản mới sẵn sàng.

### 4.2. Hỏi trợ lý

```
câu hỏi + token
  -> đọc người dùng từ CSDL, tính tập phiên bản được xem
  -> tìm bằng vector và BM25, chỉ trong tập đó
  -> trộn hạng, lấy 4 đoạn
  -> mô hình ngôn ngữ viết câu trả lời kèm số thứ tự đoạn đã dùng
  -> lọc câu không có căn cứ, kiểm tra đúng chủ đề
  -> đổi số thứ tự đoạn thành tên tài liệu và số trang
  -> ghi nhật ký, nối vào lịch sử trò chuyện, trả về giao diện
```

Trong lúc chờ mô hình (có thể hàng chục giây), máy chủ trả kết nối CSDL lại cho người khác dùng. Câu nào viết xong và qua kiểm tra thì gửi ngay về giao diện. Việc trả lời chạy ở luồng riêng, nên người hỏi rời trang thì câu trả lời vẫn được lưu.

## 5. Thiết kế cơ sở dữ liệu

### 5.1. Quan hệ giữa các bảng

```
users ----< class_members >---- class_groups
  |                                   |
  | tạo                               | được cấp quyền
  v                                   v
documents ----< document_access (theo vai trò hoặc theo lớp)
  |  \
  |   >---- chapters >---- courses
  |
  +----< document_versions ----< page_texts
                  |
                  +----< study_sets ----< study_points, study_cards, study_attempts

users ----< qa_logs        (câu hỏi, câu trả lời, nguồn)
users ----< conversations ----< conversation_turns >---- qa_logs   (lịch sử trò chuyện)
users ----< access_logs    (xem, tải, tìm, hỏi)

Ký hiệu:  A ----< B  là một A có nhiều B
```

### 5.2. Các bảng

| Bảng | Trường chính | Ghi chú |
|---|---|---|
| `users` | username, password_hash, full_name, role | `username` là duy nhất |
| `class_groups`, `class_members` | code, name; cặp người dùng – lớp | Quan hệ nhiều – nhiều |
| `courses`, `chapters` | code, name; course_id, order, title | Chương có thứ tự |
| `documents` | course_id, chapter_id, title, author, kind, license_note, current_version_id, created_by | `license_note` là căn cứ được phép dùng |
| `document_versions` | document_id, version_no, file_path, file_type, sha256, status, error | Cặp (document_id, version_no) là duy nhất |
| `document_access` | document_id, role hoặc class_id, can_view, can_download | Mỗi dòng là một quy tắc quyền |
| `page_texts` | version_id, page_no, text, from_ocr | Nguồn để dựng lại mọi chỉ mục |
| `qa_logs` | user_id, course_id, question, answer, found, citations, latency_ms, flagged_wrong, corrected_answer | `citations` lưu dạng JSON |
| `conversations`, `conversation_turns` | user_id, title, updated_at; conversation_id, log_id | Chỉ giữ thứ tự các lượt, nội dung nằm ở `qa_logs` |
| `access_logs` | user_id, action, document_id, query, created_at | Có chỉ mục theo thời gian |
| `study_sets`, `study_points`, `study_cards` | version_id, page_from, page_to, published; page_no và nội dung | Gắn với phiên bản, không gắn với tài liệu |
| `study_attempts` | set_id, user_id, correct, total | Mỗi lần học viên làm hết trắc nghiệm là một dòng |

### 5.3. Các quyết định thiết kế

| Quyết định | Lý do |
|---|---|
| Tách `documents` và `document_versions` | Tên, tác giả, quyền là chung; tệp, trạng thái và văn bản là riêng của từng bản |
| Văn bản gắn với phiên bản | Câu trả lời cũ vẫn dẫn đúng trang của bản đã dùng, kể cả khi tài liệu có bản mới |
| Lưu `citations` dạng JSON trong nhật ký | Là ảnh chụp tại lúc trả lời, không đổi theo tài liệu; chỉ đọc cả cụm nên không cần bảng riêng |
| Quyền là các dòng, không phải cột | Thêm một lớp là thêm một dòng, không phải sửa cấu trúc bảng |
| Tệp gốc để ngoài CSDL | CSDL nhỏ, sao lưu nhanh; mã băm bảo đảm tệp không bị đổi |

## 6. Dữ liệu gốc và dữ liệu dẫn xuất

Hệ thống phân biệt rõ hai loại dữ liệu:

| Loại | Gồm | Khi mất |
|---|---|---|
| Dữ liệu gốc | CSDL, tệp học liệu | Phải phục hồi từ bản sao lưu |
| Dữ liệu dẫn xuất | Chỉ mục BM25, kho vector | Tự dựng lại từ `page_texts` |

Khi khởi động hoặc khi có thay đổi, hệ thống so tập phiên bản trong CSDL với tập phiên bản trong chỉ mục, thêm phần thiếu và gỡ phần thừa. Cách này đơn giản hơn việc ghi lại từng thay đổi, và tự sửa được mọi trường hợp lệch nhau. Chi phí so sánh là O(V), với V là số phiên bản.

## 7. Bảo mật

| Nguy cơ | Cách xử lý |
|---|---|
| Đọc tài liệu không được phép | Điều kiện quyền nằm trong câu truy vấn; tìm kiếm và trợ lý dùng chung một hàm tính quyền |
| Lộ mật khẩu khi CSDL bị lấy cắp | Băm bằng bcrypt có muối |
| Giả mạo token | Token có chữ ký; vai trò luôn đọc lại từ CSDL |
| Tệp giả định dạng, tên tệp chứa đường dẫn | Kiểm tra nội dung tệp; đặt tên ngẫu nhiên khi lưu |
| Chèn mã SQL | Truy vấn qua SQLAlchemy có tham số |
| Chèn mã vào trang web qua nội dung tài liệu | Đoạn trích và câu trả lời hiện dưới dạng văn bản, không chèn thẳng HTML |
| Học liệu chứa lời lẽ điều khiển mô hình AI | Mô hình chỉ sinh chữ, không gọi được chức năng nào; câu trả lời vẫn qua các bước lọc |
| Lộ bí mật trong mã nguồn | Khoá ký token đọc từ tệp `.env`, không đưa lên Git |

Phần chưa làm: quét virus, mã hoá bản sao lưu.

## 8. Giao diện lập trình (API)

Mọi chức năng đều có API dưới đường dẫn `/api`, mô tả đầy đủ ở `docs/API_CONTRACT.md` và trang `/docs` do FastAPI tự sinh. Một số API chính:

| Phương thức, đường dẫn | Vai trò | Việc |
|---|---|---|
| POST `/auth/login` | Mọi người | Đăng nhập, nhận token |
| GET, POST `/documents` | Mọi người; giảng viên | Danh sách tài liệu được xem; tải lên |
| PUT `/documents/{id}/access` | Người tải lên | Đặt quyền xem, tải |
| GET `/search?q=` | Mọi người | Tìm toàn văn |
| POST `/ask/stream` | Mọi người | Hỏi trợ lý, nhận câu trả lời dần dần |
| GET, DELETE `/conversations/{id}` | Chủ cuộc trò chuyện | Mở lại, xoá lịch sử |
| GET, PATCH `/qa-logs` | Giảng viên | Xem lại, đánh dấu câu trả lời sai |
| POST `/study/sets` | Giảng viên | Sinh bộ ôn tập ở nền |
| GET `/stats/top-topics` | Giảng viên | Chủ đề được hỏi nhiều |

Mã trạng thái dùng thống nhất: 401 khi chưa đăng nhập, 403 khi không đủ quyền thao tác, 404 khi không có hoặc không được xem, 409 khi xung đột dữ liệu, 422 khi dữ liệu vào sai, 503 khi trợ lý bận.
