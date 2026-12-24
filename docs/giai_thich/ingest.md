# Giải thích mô-đun đọc tệp và OCR (`ingest`)

Người trình bày: Ngô Đức Hải. Mã nguồn: `backend/app/modules/ingest/`. Phần xử lý tiếng Việt xem thêm `vn_text.md`.

## 1. Mô-đun làm gì
Biến tệp PDF, DOCX, PPTX thành **văn bản theo từng trang**. Tìm kiếm và trợ lý chỉ làm việc với văn bản này, và nhờ có số trang mà dẫn nguồn được.

| Tệp | Nhiệm vụ |
|---|---|
| `extract.py` | Đọc ba loại tệp, quyết định trang nào cần OCR, chia trang |
| `cleaning.py` | Làm sạch văn bản, phát hiện phông cũ, bỏ tiêu đề lặp |
| `ocr.py` | Gọi Tesseract để đọc chữ trong ảnh |
| `service.py` | Xử lý một phiên bản và ghi trạng thái |
| `jobs.py` | Hàng đợi chạy nền |

**Phần dùng thư viện:** PyMuPDF, python-docx, python-pptx (mở tệp), Tesseract (nhận dạng chữ).
**Phần nhóm tự viết:** quy tắc phát hiện trang scan và phông cũ, làm sạch, nối dòng, bỏ tiêu đề lặp, chia trang DOCX, hàng đợi.

## 2. "Trang" của từng loại tệp
| Loại | Một trang là |
|---|---|
| PDF | Một trang PDF |
| PPTX | Một slide, gồm cả ghi chú |
| DOCX | Một khối tối đa 3000 ký tự, vì Word không lưu số trang trong tệp |

## 3. Khi nào chạy OCR
OCR chậm (khoảng 2–3 giây mỗi trang) nên chỉ dùng khi cần:
1. Trang có dưới 30 ký tự nhưng có ảnh hoặc nét vẽ: trang scan.
2. Trang có dưới 200 ký tự và ảnh phủ từ nửa trang: trang scan có in thêm số trang.
3. Trên 3% ký tự là loại không bao giờ có trong tiếng Việt Unicode (`®`, `¬`, `Ë`...): tài liệu dùng phông cũ TCVN3 hoặc VNI. Hình trang vẫn đúng nên đọc từ hình.

DOCX dùng phông cũ thì không có hình để đọc, nên hệ thống báo giảng viên chuyển phông hoặc xuất ra PDF.

## 4. Làm sạch
- **Nối dòng:** PDF ngắt dòng ở lề phải. Dòng bắt đầu bằng chữ thường được nối vào dòng trước, trừ mục liệt kê và dòng mã nguồn.
- **Bỏ tiêu đề lặp:** thay số bằng `#` rồi đếm dòng đầu và dòng cuối của các trang; dòng lặp ở từ 60% số trang thì bỏ. Nếu giữ, từ "Giáo trình" có ở mọi trang sẽ làm nhiễu xếp hạng.

## 5. Xử lý nền
`pending → processing → ready` hoặc `failed` (kèm lý do).
- Tải lên xong trả lời ngay, OCR chạy ở luồng riêng, trang web không bị chậm.
- Trạng thái lưu trong CSDL, nên máy chủ tắt giữa chừng thì lần khởi động sau tự làm lại.
- Nhận việc bằng một câu `UPDATE ... WHERE status = 'pending'`, nên hai luồng không thể cùng xử lý một tệp.

## 6. Độ phức tạp
| Việc | Độ phức tạp |
|---|---|
| Làm sạch, nối dòng, phát hiện phông cũ | O(n) theo số ký tự |
| Bỏ tiêu đề lặp | O(P) theo số trang |
| Chia khối DOCX | O(n) |
| OCR | O(P / W), với W là số trang chạy song song |

Đo thực tế: 12 trang scan mất 28,5 giây với 3 luồng trên máy 4 nhân.

## 7. Hạn chế
- OCR có thể sai dấu ở vài chữ (`mảng` thành `mắng`), vì vậy tìm kiếm không dấu rất cần thiết.
- Công thức toán, sơ đồ và chữ viết tay chưa đọc được. Chữ trong hộp văn bản (text box) của Word chưa được lấy.
- Số trang của DOCX là số khối, không trùng số trang khi mở bằng Word.
- Khi khoảng trắng tình cờ thẳng hàng, Tesseract có thể tưởng trang có hai cột và đảo thứ tự câu.

## 8. Câu hỏi vấn đáp có thể gặp
1. **Vì sao không OCR mọi trang cho đơn giản?** Chậm hơn hàng trăm lần và kém chính xác hơn lấy thẳng văn bản có sẵn.
2. **Vì sao OCR chạy nhiều luồng mà vẽ trang thì không?** Tesseract là tiến trình riêng nên chạy song song được; PyMuPDF không an toàn với đa luồng.
3. **Vì sao dùng 300 dpi?** Thử từ 150 đến 300 dpi đều đúng trên 99,8% với chữ 12pt; chọn 300 để chừa phần cho chữ nhỏ và bản scan xấu.
4. **Trang trắng thì sao?** Giữ lại với văn bản rỗng, để số trang khớp tệp gốc.
5. **Dữ liệu có gửi ra ngoài không?** Không. Tesseract chạy ngay trên máy chủ.
