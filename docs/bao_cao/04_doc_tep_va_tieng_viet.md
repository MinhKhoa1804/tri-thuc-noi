# Mô-đun đọc tệp, OCR và xử lý tiếng Việt

Người trình bày: Ngô Đức Hải. Mã nguồn: `backend/app/modules/ingest/`.

## 1. Bài toán

Đầu vào là tệp PDF, DOCX hoặc PPTX do giảng viên tải lên. Đầu ra là văn bản của **từng trang**, đã sạch và cùng một dạng mã. Mọi chức năng phía sau (tìm kiếm, trợ lý, ôn tập) chỉ làm việc với văn bản này, và nhờ có số trang nên dẫn nguồn được.

Có bốn khó khăn:

1. Mỗi loại tệp có cách lưu khác nhau. Word không lưu số trang; PDF lưu vị trí từng chữ chứ không lưu câu.
2. Tài liệu scan không có chữ, chỉ có ảnh.
3. Tài liệu cũ dùng phông TCVN3 hoặc VNI: nhìn đúng nhưng mã ký tự sai.
4. Cùng một chữ tiếng Việt có nhiều cách mã hoá, nên hai chuỗi trông giống nhau lại so sánh ra khác nhau.

**Phần dùng thư viện:** PyMuPDF, python-docx, python-pptx (mở tệp); Tesseract (nhận dạng chữ trong ảnh); `underthesea` (tách từ). **Phần nhóm tự viết:** mọi quy tắc và thuật toán ở mục 3.

## 2. Cấu trúc dữ liệu

| Cấu trúc | Nội dung | Vì sao chọn |
|---|---|---|
| `Page(version_id, page_no, text, from_ocr)` | Một trang văn bản | Đơn vị trao đổi chung giữa các mô-đun |
| Bảng `page_texts` | Các `Page` lưu trong CSDL | Dựng lại được mọi chỉ mục mà không phải đọc lại tệp gốc |
| Cột `status` của phiên bản | `pending → processing → ready / failed` | Hàng đợi nằm trong CSDL nên máy chủ tắt giữa chừng không mất việc |

## 3. Thuật toán

### 3.1. Khôi phục dấu cách trong PDF

Nhiều tệp PDF không ghi ký tự dấu cách mà chỉ chừa khoảng trống giữa hai chữ. Khi nạp giáo trình C dài 322 trang, nhóm phát hiện "bộ nhớ của" bị đọc thành "bộnhớcủa", làm tìm kiếm không ra. Cách sửa là xét khe giữa hai chữ liền nhau:

```
với mỗi cặp chữ (trái, phải) trong một dòng:
    khe = mép_trái(phải) − mép_phải(trái)
    nếu khe > 0,15 × cỡ_chữ và cả hai không phải dấu cách: đánh dấu thiếu dấu cách
nếu hơn nửa số khe bị đánh dấu: bỏ hết đánh dấu     # tiêu đề giãn chữ "C H Ư Ơ N G"
chèn dấu cách vào các chỗ đã đánh dấu
```

Dấu cách thường rộng khoảng 0,25 cỡ chữ, còn khe trong một từ gần bằng 0, nên ngưỡng 0,15 nằm giữa. Trên giáo trình này, thuật toán khôi phục 10.043 từ bị dính trong tổng số 117.115 từ (khoảng 8,6%).

### 3.2. Khôi phục thứ tự đọc

PDF lưu chữ theo thứ tự vẽ. Tệp xuất từ trình duyệt thường vẽ mọi tiêu đề sau cùng, nên tiêu đề dồn xuống cuối trang. Nhóm sắp các khối chữ theo toạ độ dọc. Nếu có hai khối nằm cạnh nhau (trang hai cột, bảng) thì giữ thứ tự gốc, vì sắp theo chiều dọc sẽ trộn hai cột.

### 3.3. Quyết định trang nào cần OCR

OCR chậm và kém chính xác hơn lấy chữ có sẵn, nên chỉ dùng khi cần:

| Điều kiện | Kết luận |
|---|---|
| Trên 3% ký tự không thuộc tiếng Việt Unicode | Phông cũ hoặc hỏng mã: đọc từ hình |
| Dưới 30 ký tự, có ảnh hoặc nét vẽ | Trang scan |
| Dưới 200 ký tự, ảnh phủ từ nửa trang | Trang scan có in thêm số trang |
| Còn lại | Lấy chữ có sẵn |

### 3.4. Làm sạch

- **Nối dòng:** dòng bắt đầu bằng chữ thường là phần tiếp của dòng trước, trừ mục liệt kê và dòng mã nguồn.
- **Bỏ tiêu đề lặp:** thay số bằng `#`, đếm dòng đầu và dòng cuối của các trang bằng bảng băm; dòng lặp ở từ 60% số trang thì bỏ.

### 3.5. Chuẩn hoá tiếng Việt

1. Tách chữ về dạng tổ hợp (NFD), trong đó dấu thanh là ký tự riêng.
2. Chuyển dấu thanh về kiểu mới: `hòa` thành `hoà`, `thủy` thành `thuỷ`.
3. Ghép lại dạng dựng sẵn (NFC).

Bỏ dấu cũng làm trên NFD: xoá mọi ký tự dấu, riêng `đ` thay bằng bảng vì Unicode coi đó là chữ cái độc lập.

Ví dụ với chữ `hòa` gõ kiểu cũ:

| Bước | Chuỗi ký tự |
|---|---|
| Đầu vào (NFC) | `h`, `ò`, `a` |
| Tách tổ hợp (NFD) | `h`, `o`, dấu huyền, `a` |
| Chuyển dấu ra sau nguyên âm thứ hai | `h`, `o`, `a`, dấu huyền |
| Ghép lại (NFC) | `h`, `o`, `à` → `hoà` |
| Nếu bỏ dấu | `h`, `o`, `a` → `hoa` |

Quy tắc đổi chỗ chỉ áp dụng cho ba cặp `oa`, `oe`, `uy`. Chữ `quý` không bị đổi, vì dấu đã nằm trên `y`.

### 3.6. Trang của từng loại tệp

| Loại tệp | Một trang là |
|---|---|
| PDF | Một trang PDF |
| PPTX | Một slide, gồm cả ghi chú |
| DOCX, máy chủ có Word | Một trang thật, giống khi mở bằng Word |
| DOCX, máy chủ không có Word | Một khối tối đa 3000 ký tự, vì tệp Word không lưu vị trí ngắt trang |

Trang đọc hiện ảnh của trang gốc, vì văn bản trích xuất mất bảng, hình và định dạng. Máy chủ chỉ gửi ảnh từng trang, không gửi cả tệp, để người chỉ có quyền xem không lấy được tệp gốc.

### 3.7. Xử lý ở luồng nền

OCR một tài liệu dài mất vài phút, nên việc tải lên trả lời ngay rồi xử lý ở luồng khác. Luồng nền nhận việc bằng một câu lệnh duy nhất:

```
UPDATE document_versions SET status = 'processing'
WHERE id = ? AND status = 'pending'
```

Nếu hai luồng cùng nhận một tệp, chỉ một luồng sửa được dòng này; luồng kia thấy số dòng bị sửa bằng 0 nên bỏ qua.

Tài liệu có thể bị xoá khi đang xử lý, và SQLite cấp lại số của phiên bản vừa xoá cho tệp tải lên sau. Vì vậy lúc ghi kết quả, hệ thống so cả số lẫn đường dẫn tệp (tên ngẫu nhiên, không trùng); khác thì bỏ kết quả. Nhờ đó nội dung của tài liệu cũ không lọt sang tài liệu mới.

## 4. Độ phức tạp

Gọi n là số ký tự, P là số trang, b là số khối chữ trên một trang, W là số trang OCR song song.

| Bước | Thời gian |
|---|---|
| Khôi phục dấu cách, làm sạch, nối dòng, chuẩn hoá, bỏ dấu | O(n) |
| Sắp thứ tự đọc | O(b log b) mỗi trang |
| Bỏ tiêu đề lặp | O(P) |
| OCR | O(P / W) lần nhận dạng, chiếm gần hết thời gian |

## 5. Kết quả thử nghiệm

Bộ thử gồm 18 học liệu công khai (11 PDF có chữ, 2 PDF scan, 3 DOCX, 2 PPTX), tổng cộng 456 trang. Hệ thống xử lý thành công cả 18 tệp.

| Phép đo | Kết quả |
|---|---|
| Đọc chữ giáo trình 322 trang | khoảng 3–4 giây |
| OCR 12 trang scan, 3 trang song song, máy 4 nhân | 28,5 giây |
| Nhận dạng ở 150–300 dpi, chữ 12pt | đúng trên 99,8% ký tự |

**Lỗi phát hiện nhờ dữ liệu thật.** Giới hạn "một luồng cho mỗi trang" đặt cho Tesseract vô tình áp dụng cho cả mô hình nhúng vector, khiến việc lập chỉ mục chậm khoảng 1,5 lần (316 ms so với 216 ms mỗi đoạn). Nhóm đã chuyển giới hạn vào đúng lúc gọi OCR.

## 6. Hạn chế và hướng phát triển

- OCR đọc tốt văn xuôi nhưng còn sai ở ký hiệu toán (`σ`, `⋈`) và bảng nhiều cột. Hướng phát triển: nhận dạng riêng vùng bảng và công thức.
- Máy chủ không có Word thì số trang của DOCX là số khối 3000 ký tự, không phải trang in.
- Tách từ có thể sai với công thức, nên mô-đun tìm kiếm vẫn lập chỉ mục theo từng âm tiết.
