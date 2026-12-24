# Hợp đồng API (v0.1)

Mọi đường dẫn có tiền tố `/api`. Xác thực bằng header `Authorization: Bearer <token>` (trừ `/auth/login`, `/health`).
Lỗi trả `{ "detail": "<thông báo tiếng Việt>" }`. Thời gian dạng ISO 8601.

## Kiểu dữ liệu
```jsonc
// User
{ "id": 1, "username": "gv01", "full_name": "Giảng viên A", "role": "lecturer", "class_ids": [1] }
// Course
{ "id": 1, "code": "KTLT", "name": "Kỹ thuật lập trình",
  "chapters": [{ "id": 3, "order": 1, "title": "Chương 1. Tổng quan" }] }
// Document
{ "id": 10, "course_id": 1, "chapter_id": 3, "title": "Giáo trình KTLT", "author": "Tác giả X",
  "kind": "giao_trinh",            // giao_trinh | bai_giang | slide | de_cuong
  "license_note": "Tài liệu nội bộ, được phép sử dụng",
  "current_version": { "id": 21, "version_no": 2, "file_type": "pdf",
                       "status": "ready", "uploaded_at": "2026-12-24T09:00:00" },
  "can_download": true }
// SearchHit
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
  "corrected_answer": null, "created_at": "..." }
```

## Endpoint
| Phương thức | Đường dẫn | Vai trò | Vào → Ra |
|---|---|---|---|
| POST | `/auth/login` | — | `{username,password}` → `{access_token,token_type}` |
| GET | `/auth/me` | mọi | → `User` |
| GET | `/courses` | mọi | → `Course[]` |
| POST | `/courses` | admin | `{code,name,chapters:[{order,title}]}` → `Course` |
| GET | `/documents?course_id&chapter_id&q` | mọi | → `Document[]` (chỉ tài liệu được xem) |
| POST | `/documents` (multipart) | lecturer, admin | `course_id,title,author,kind,license_note,chapter_id?,file` → `Document` |
| GET | `/documents/{id}` | mọi (có quyền) | → `Document` + `versions[]` |
| POST | `/documents/{id}/versions` (multipart) | lecturer, admin | `file` → `Document` |
| GET | `/documents/{id}/download?version_no` | có `can_download` | → tệp |
| PUT | `/documents/{id}/access` | lecturer, admin | `[{role?,class_id?,can_view,can_download}]` → `204` |
| GET | `/ingest/versions/{id}/status` | lecturer, admin | → `{status,pages,ocr_pages,error}` |
| GET | `/search?q&course_id&k=10` | mọi | → `SearchHit[]` |
| POST | `/ask` | mọi | `{question,course_id?}` → `Answer` |
| GET | `/qa-logs?course_id&flagged&page` | lecturer, admin | → `{items:QaLog[],total}` |
| PATCH | `/qa-logs/{id}` | lecturer, admin | `{flagged_wrong,note?,corrected_answer?}` → `QaLog` |
| GET | `/stats/overview?days=30` | lecturer, admin | → `{visits_by_day:[{date,count}],documents,questions,unanswered_rate}` |
| GET | `/stats/top-documents?days&limit` | lecturer, admin | → `[{document_id,title,views,downloads}]` |
| GET | `/stats/top-topics?days&limit&course_id` | lecturer, admin | → `[{topic,count,sample_questions:[]}]` |
