# Hợp đồng API (v0.4)

Mọi đường dẫn có tiền tố `/api`. Xác thực bằng header `Authorization: Bearer <token>` (trừ `/auth/login`, `/health`).
Lỗi trả `{ "detail": "<thông báo tiếng Việt>" }`. Thời gian dạng ISO 8601, giờ UTC có đuôi `Z`.
Mã lỗi: 401 chưa đăng nhập · 403 không đủ quyền · 404 không có hoặc không được xem · 409 xung đột (trùng mã, đang được dùng) · 413 tệp quá lớn (mặc định 50 MB) · 415 sai định dạng tệp · 422 dữ liệu không hợp lệ (kể cả số quá lớn hoặc ký tự hỏng) · 429 thử mật khẩu quá nhiều lần.

Câu báo lỗi 422 nêu tên ô bằng tiếng Việt; bảng tên nằm ở `backend/app/core/errors.py`, thêm ô mới thì ghi thêm vào đó.

Vai trò: `admin` (quản trị viên tối cao, đúng một người) · `co_admin` (đồng quản trị viên) · `lecturer` · `student`. Trong bảng dưới, cột vai trò ghi `admin` nghĩa là cả `admin` lẫn `co_admin`, trừ chỗ ghi rõ.

## Kiểu dữ liệu
```jsonc
// User
{ "id": 1, "username": "gv01", "full_name": "Giảng viên A", "role": "lecturer", "class_ids": [1] }
// AdminUser = User + { "locked": false }
// Course
{ "id": 1, "code": "KTLT", "name": "Kỹ thuật lập trình",
  "chapters": [{ "id": 3, "order": 1, "title": "Chương 1. Tổng quan" }] }
// Document
{ "id": 10, "course_id": 1, "chapter_id": 3, "title": "Giáo trình KTLT", "author": "Tác giả X",
  "kind": "giao_trinh",            // giao_trinh | bai_giang | slide | de_cuong
  "license_note": "Tài liệu nội bộ, được phép sử dụng",
  "current_version": { "id": 21, "version_no": 2, "file_type": "pdf",
                       "status": "ready", "uploaded_at": "2026-12-24T09:00:00Z" },
                       // status: pending | processing | ready | failed
  "can_download": true,
  "can_manage": true }             // được sửa, xoá, thêm phiên bản, cấp quyền
// DocumentDetail = Document +
{ "versions": [/* như current_version, mới nhất trước */],
  "access": [/* AccessRule */] }   // null nếu can_manage = false
// AccessRule: đúng một trong hai role ("lecturer" | "student") hoặc class_id
{ "role": "student", "class_id": null, "can_view": true, "can_download": false }
// Class
{ "id": 1, "code": "KTLT-01", "name": "Lớp KTLT 01" }
// SearchHit. snippet là văn bản thuần xen <mark>…</mark>, KHÔNG phải HTML an toàn (có thể chứa "<stdio.h>"):
// giao diện tự tách theo <mark>, không dùng innerHTML
{ "version_id": 21, "document_title": "Giáo trình KTLT", "page_no": 37, "score": 7.82,
  "snippet": "... thuật toán <mark>sắp xếp nhanh</mark> chọn phần tử chốt ..." }
// Answer
{ "question": "Quicksort có độ phức tạp bao nhiêu?",
  "text": "Trung bình O(n log n), xấu nhất O(n²) [1].",
  "found": true,
  "citations": [{ "version_id": 21, "document_title": "Giáo trình KTLT", "page_no": 37,
                  "quote": "Độ phức tạp trung bình của sắp xếp nhanh là O(n log n)..." }] }
// QaLog
{ "id": 5, "user_full_name": "Học viên 07", "course_id": 1, "question": "...", "answer": "...",
  "found": true, "citations": [/* Citation */], "flagged_wrong": false, "flag_note": null,
  "corrected_answer": null, "latency_ms": 21500, "created_at": "2026-12-24T09:00:00Z" }

// StudySet (status: pending | ready | failed)
{ "id": 1, "title": "Chương 1", "document_id": 1, "document_title": "...", "course_id": 1, "version_id": 3,
  "page_from": 5, "page_to": 80, "target": 12, "card_count": 12, "status": "ready", "error": null,
  "published": true, "can_manage": false, "created_at": "2026-12-24T09:00:00Z" }

// StudySetDetail = StudySet kèm:
{ "summary": [{ "id": 1, "page_no": 5, "heading": "Tên mục, có thể rỗng", "text": "..." }],
  "cards": [{ "id": 1, "page_no": 45, "term": "Array", "description": "..." }],
  "quiz": [{ "card_id": 1, "page_no": 45, "text": "...", "options": ["...4 lựa chọn"], "correct": 0 }] }

// Notice, phía người nhận. Ba mốc cuối là null khi chưa tới bước đó
{ "id": 1, "title": "Nộp lại danh sách nhóm", "body": "...", "due_at": "2026-12-30T10:00:00Z", "urgent": true,
  "file_name": null, "created_at": "2026-12-26T09:00:00Z", "sender": "Giảng viên A",
  "read_at": null, "received_at": null, "done_at": null }
// SentNotice, phía người gửi: không có sender và ba mốc, thay bằng số người đã tới từng bước
{ "audience": "KTLT-01, 2 người chọn riêng", "recipients": 7, "read": 5, "received": 4, "done": 2 }
```

## Endpoint
| Phương thức | Đường dẫn | Vai trò | Vào → Ra |
|---|---|---|---|
| POST | `/auth/login` | — | `{username,password}` → `{access_token,token_type}`. Tên đăng nhập không phân biệt hoa thường. Một tên thử sai 10 lần trong 15 phút thì `429`, header `Retry-After` là số giây phải chờ |
| GET | `/auth/me` | mọi | → `User` |
| GET | `/auth/profile` | mọi | → `{username,full_name,role,classes:[tên lớp],email,phone,bio}` của chính mình |
| PUT | `/auth/profile` | mọi | `{email,phone,bio}` (chuỗi rỗng là xoá) → như trên. Họ tên, vai trò, lớp gửi kèm thì bị bỏ qua. Sai dạng thì `422` |
| GET | `/courses` | mọi | → `Course[]` |
| POST | `/courses` | admin | `{code,name,chapters:[{order,title}]}` → `Course` |
| PUT | `/courses/{id}` | admin | `{code,name,chapters:[{id?,order,title}]}` (danh sách chương đầy đủ) → `Course` |
| DELETE | `/courses/{id}` | admin | → `204`; còn tài liệu thì `409` |
| POST | `/auth/password` | mọi | `{current_password,new_password}` → `{access_token,token_type}`; token cũ hết hiệu lực, phải lưu token mới. Sai mật khẩu hiện tại thì `422`; sai 10 lần trong 15 phút thì `429` kèm `Retry-After`, đếm chung với `/admin/transfer` và tách khỏi đăng nhập |
| GET | `/admin/users?q&role&class_id&page` | admin | → `{items:AdminUser[],total}`, 50 người mỗi trang; `q` tìm trong tên đăng nhập và họ tên, không phân biệt dấu và hoa thường |
| POST | `/admin/users` | admin | `{username,full_name,role,password,class_ids?}` → `201 AdminUser`; mật khẩu từ 8 ký tự; trùng tên đăng nhập thì `409`. Chỉ `admin` tạo được `co_admin` (`403`); không tạo được `admin` (`409`) |
| PATCH | `/admin/users/{id}` | admin | `{full_name?,role?,password?,class_ids?,locked?:true}` → `AdminUser`; đặt mật khẩu mới là mở khoá; `409` khi tự khoá, tự đổi vai trò, hoặc đổi thành `admin`; `403` khi `co_admin` sửa quản trị viên khác hoặc thêm `co_admin` |
| DELETE | `/admin/users/{id}` | admin | → `204`; `409` nếu đã có tài liệu hoặc nhật ký; `403` khi `co_admin` xoá quản trị viên khác |
| POST | `/admin/transfer` | chỉ `admin` | `{user_id,password}` (mật khẩu của người đang chuyển) → `204`; người chuyển thành `co_admin`. Sai mật khẩu `422`, quá nhiều lần `429` như `/auth/password`; người nhận không phải `co_admin` đang hoạt động `409` |
| GET, POST | `/admin/classes` | admin | `{code,name}` → `Class` kèm `member_count` |
| PUT, DELETE | `/admin/classes/{id}` | admin | như trên; xoá lớp đang được cấp quyền thì `409` |
| POST | `/admin/classes/{id}/import` | admin | multipart: `file` (.xlsx), `confirm` (mặc định `false`, chỉ xem trước) → `{rows:[{line,username,full_name,status,note}],done,accounts_file}`; `status`: `new\|add\|member\|error`; `accounts_file` là tệp .xlsx dạng base64, chỉ có khi vừa tạo tài khoản. Tệp không dùng được thì `422` |
| GET | `/classes` | lecturer, admin | → `Class[]` (để chọn khi cấp quyền) |
| GET | `/documents?course_id&chapter_id&q` | mọi | → `Document[]` (chỉ tài liệu được xem) |
| POST | `/documents` (multipart) | lecturer, admin | `course_id,title,author,kind,license_note,chapter_id?,file` → `DocumentDetail`. Mới tạo chỉ người tải lên và admin thấy, cần cấp quyền để học viên xem |
| GET | `/documents/same-file?sha256` | lecturer, admin | → `[{id,title}]`, tài liệu mình được xem đang chứa đúng tệp này (tính cả phiên bản cũ), để cảnh báo trước khi tải lên. `sha256` là 64 ký tự thập lục phân viết thường, sai dạng thì `422` |
| GET | `/documents/{id}` | mọi (có quyền) | → `DocumentDetail` |
| PATCH | `/documents/{id}` | người tải lên, admin | trường cần sửa: `{title?,author?,kind?,license_note?,course_id?,chapter_id?}` → `DocumentDetail` |
| DELETE | `/documents/{id}` | người tải lên, admin | → `204` |
| POST | `/documents/{id}/versions` (multipart) | người tải lên, admin | `file` → `DocumentDetail` |
| GET | `/documents/{id}/download?version_no` | có `can_download` | → tệp |
| PUT | `/documents/{id}/access` | người tải lên, admin | `AccessRule[]` (thay toàn bộ) → `204` |
| GET | `/ingest/versions/{id}/status` | người tải lên, admin | → `{status,pages,ocr_pages,error}`; `error` là lý do khi `failed` |
| GET | `/ingest/versions/{id}/pages/{page_no}` | mọi (có quyền xem) | → `{version_id,document_id,page_no,total_pages,text,from_ocr,has_image}`; `404` nếu chưa xử lý xong |
| GET | `/ingest/versions/{id}/pages/{page_no}/image` | mọi (có quyền xem) | → ảnh PNG/JPEG của trang, giống bản gốc; `404` khi `has_image` là `false` |
| POST | `/ingest/versions/{id}/reprocess` | người tải lên, admin | → `202 {status:"pending"}`; đang xử lý thì `409` |
| GET | `/search?q&course_id&k=10` | mọi | → `SearchHit[]`, chỉ trong tài liệu được xem; `q` tối đa 200 ký tự, trống thì trả `[]`; `k` từ 1 đến 50 |
| POST | `/ask` | mọi | `{question,course_id?}` → `Answer`; `question` từ 1 đến 500 ký tự. Có thể mất hàng chục giây. `[i]` trong `text` ứng với `citations[i-1]`; `text`, `quote` là văn bản thuần. `409` khi câu trước của chính người gọi chưa trả lời xong; `503` khi trợ lý bận hoặc chưa bật |
| POST | `/ask/stream` | mọi | `{question,course_id?,conversation_id?}` → trả lời dần và lưu vào lịch sử, xem mục "Trả lời dần". Không có `conversation_id` thì mở cuộc trò chuyện mới. `404` nếu cuộc trò chuyện không phải của mình; `409` khi câu trước của chính người gọi chưa trả lời xong, kể cả câu đã rời trang; `503` khi trợ lý bận |
| GET | `/ask/suggestions?course_id` | mọi | → `string[]`, tối đa 4 câu hỏi, chọn ngẫu nhiên từ tài liệu người gọi được xem; có thể rỗng |
| GET | `/conversations` | mọi | → `[{id,title,updated_at}]`, 50 cuộc trò chuyện gần nhất của chính mình |
| GET | `/conversations/{id}` | chủ cuộc trò chuyện | → `{id,title,updated_at,turns:[{id,course_id,question,answer,found,citations,created_at}]}`, cũ trước. `answer` là `null` và `citations` rỗng khi không còn quyền xem nguồn. Người khác, kể cả admin, nhận `404` |
| DELETE | `/conversations/{id}` | chủ cuộc trò chuyện | → `204`; nhật ký `/qa-logs` vẫn còn |
| GET | `/qa-logs?course_id&flagged&page` | lecturer, admin | → `{items:QaLog[],total}`, 20 câu mỗi trang, mới nhất trước; giảng viên chỉ thấy câu mà mình xem được mọi nguồn đã dẫn |
| PATCH | `/qa-logs/{id}` | lecturer, admin | `{flagged_wrong,note?,corrected_answer?}` → `QaLog`; trường không gửi thì giữ nguyên |
| GET | `/study/documents/{id}/outline` | lecturer, admin (có quyền xem) | → `{total_pages,chapters:[{title,page_from,page_to}]}`; `409` nếu tài liệu chưa xử lý xong |
| GET | `/study/sets` | mọi | → `StudySet[]`; học viên chỉ thấy bộ đã công bố của tài liệu được xem |
| POST | `/study/sets` | lecturer, admin | `{document_id,title,page_from,page_to,target=12}` (`target` từ 4 đến 30) → `202 StudySetDetail`, tóm tắt rồi tới thẻ sinh dần ở nền; `409` khi đang có 3 bộ chờ |
| GET | `/study/sets/{id}` | mọi (có quyền) | → `StudySetDetail`; gọi lại để xem tiến độ khi `status` là `pending` |
| PATCH | `/study/sets/{id}` | người tạo, admin | `{title?,published?}` → `StudySetDetail` |
| DELETE | `/study/sets/{id}` | người tạo, admin | → `204` |
| DELETE | `/study/sets/{id}/cards/{card_id}` | người tạo, admin | → `204`; câu trắc nghiệm tự ghép lại |
| DELETE | `/study/sets/{id}/points/{point_id}` | người tạo, admin | → `204`; xoá một ý của bản tóm tắt |
| POST | `/study/sets/{id}/attempts` | học viên | `{card_ids,answers}` → `201 {correct,total}`. `card_ids` là mã các thẻ lúc mở bài, `answers` là lựa chọn (0–3) của từng câu trong `quiz`, đủ mọi câu. Máy chủ tự chấm. Vai trò khác `403`; thẻ đã đổi `409`; thiếu câu `422` |
| GET | `/stats/overview?days=30` | lecturer, admin | → `{visits_by_day:[{date,count}],documents,questions,unanswered_rate}`. `days` từ 1 đến 365, tính cả hôm nay, theo ngày Việt Nam; ngày trống có `count` 0. Tính trên toàn thư viện. `unanswered_rate` từ 0 đến 1, `null` khi chưa có câu hỏi |
| GET | `/stats/top-documents?days&limit` | lecturer, admin | → `[{document_id,title,views,downloads}]`, chỉ tài liệu người gọi được xem; `limit` từ 1 đến 50 |
| GET | `/stats/top-topics?days&limit&course_id` | lecturer, admin | → `[{topic,count,sample_questions:[]}]`, gom từ những câu người gọi được xem (như `/qa-logs`), chủ đề có từ 2 câu hỏi, tối đa 3 câu mẫu khác nhau |
| GET | `/stats/study-sets` | lecturer, admin | → `[{id,title,document_title,creator,created_at,published,students,done,average}]`; giảng viên chỉ thấy bộ mình tạo. `students` là số học viên cần làm, `done` là số người đã làm, `average` từ 0 đến 1 tính theo lần tốt nhất, `null` khi chưa ai làm |
| GET | `/stats/study-sets/{id}` | người tạo, admin | → `[{username,full_name,classes,attempts,best_correct,best_total,last_at}]`, ai chưa làm đứng trước |
| GET | `/stats/assignments?page` | lecturer, admin | → `{items:[{id,title,sender,audience,due_at,urgent,created_at,recipients,read,done}],total}`, 50 việc mỗi trang; giảng viên chỉ thấy việc mình giao. Không kèm nội dung và tên người nhận |
| GET | `/notices?page` | mọi | → `{items:Notice[],total}`, 50 tin mỗi trang. Khẩn chưa hoàn thành đứng trước (hạn gần trước), còn lại mới nhất trước |
| GET | `/notices/unread` | mọi | → `{unread,urgent}`: số tin chưa đọc, số việc khẩn chưa hoàn thành |
| POST | `/notices/{id}/step` | người nhận | `{step}` là `read`, `received` hoặc `done` → `204`; ghi luôn các bước trước, bấm lại thì giữ mốc cũ. Không phải người nhận thì `404` |
| GET | `/notices/{id}/file` | người gửi, người nhận | → tệp đính kèm |
| GET | `/notices/targets` | lecturer, admin | → `{can_send_all,classes:Class[],people:[{id,username,full_name,class_ids}]}`: những nơi mình gửi được |
| POST | `/notices` (multipart) | lecturer, admin | `title,body,due_at,urgent?,to_all?,class_ids*,user_ids*,file?` → `201 SentNotice`. `due_at` phải kèm múi giờ và ở tương lai; thiếu mục bắt buộc, không có người nhận, hoặc giảng viên chọn người ngoài học viên lớp mình thì `422`; giảng viên gửi `to_all` thì `403` |
| GET | `/notices/sent?page` | lecturer, admin | → `{items:SentNotice[],total}`, chỉ tin mình gửi |
| GET | `/notices/{id}/recipients` | người gửi | → `[{username,full_name,read_at,received_at,done_at}]`, ai chưa xong đứng trước |

## Trả lời dần (`POST /ask/stream`)

Phản hồi là `application/x-ndjson`: mỗi dòng một JSON, theo thứ tự:

```jsonc
{ "type": "reading", "pages": [{ "document_title": "Ngăn xếp", "page_no": 1 }] }  // đã tìm xong, đang đọc các trang này
{ "type": "text", "text": "Ngăn xếp là..." }   // TOÀN BỘ phần đã viết và đã kiểm tra tới lúc này; có thể không có dòng nào
{ "type": "done", "answer": { /* Answer */ }, "conversation_id": 12 }  // null nếu cuộc trò chuyện vừa bị xoá
{ "type": "error", "detail": "..." }           // thay cho "done" khi lỗi giữa chừng; lượt hỏi không được lưu
```

Luồng luôn kết thúc bằng `done` hoặc `error`; dừng mà thiếu cả hai nghĩa là mất kết nối. Đóng kết nối giữa chừng thì máy chủ vẫn trả lời xong và lưu vào lịch sử.
