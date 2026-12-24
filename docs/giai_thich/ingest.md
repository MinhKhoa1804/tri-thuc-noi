# Giải thích mô-đun đọc tệp và OCR (`ingest`)

Người trình bày: Ngô Đức Hải. Mã nguồn: `backend/app/modules/ingest/`. Phần xử lý tiếng Việt xem thêm `vn_text.md`.

## 1. Mô-đun làm gì
Biến tệp PDF, DOCX, PPTX thành **văn bản theo từng trang**. Tìm kiếm và trợ lý chỉ làm việc với văn bản này, và nhờ có số trang mà dẫn nguồn được.

| Tệp | Nhiệm vụ |
|---|---|
| `extract.py` | Đọc ba loại tệp, quyết định trang nào cần OCR, chia trang |
| `cleaning.py` | Làm sạch văn bản, phát hiện phông cũ, bỏ tiêu đề lặp |
| `office.py` | Đổi DOCX, PPTX sang PDF bằng Word, PowerPoint trên máy chủ |
| `preview.py` | Vẽ trang thành ảnh cho trang đọc |
| `ocr.py` | Gọi Tesseract để đọc chữ trong ảnh |
| `service.py` | Xử lý một phiên bản và ghi trạng thái |
| `jobs.py` | Hàng đợi chạy nền |

**Phần dùng thư viện:** Microsoft Office (đổi sang PDF, không bắt buộc), PyMuPDF, python-docx, python-pptx (mở tệp), Tesseract (nhận dạng chữ).
**Phần nhóm tự viết:** quy tắc phát hiện trang scan và phông cũ, làm sạch, nối dòng, bỏ tiêu đề lặp, chia trang DOCX, hàng đợi.

## 2. "Trang" của từng loại tệp
| Loại | Một trang là |
|---|---|
| PDF | Một trang PDF |
| PPTX | Một slide, gồm cả ghi chú |
| DOCX, máy chủ có Word | Một trang thật, giống khi mở bằng Word |
| DOCX, máy chủ không có Word | Một khối tối đa 3000 ký tự, vì tệp Word không lưu vị trí ngắt trang |

**Hiện trang giống bản gốc.** Văn bản trích xuất mất bảng, hình và định dạng, chỉ hợp cho tìm kiếm và trợ lý. Vì vậy trang đọc hiện ảnh của trang gốc:
1. DOCX, PPTX được đổi sang PDF một lần lúc xử lý, lưu cạnh tệp gốc (`<tên>.docx.pdf`).
2. Khi người dùng mở một trang, máy chủ vẽ đúng trang đó thành ảnh rộng 1400 điểm ảnh.
3. Chỉ hiện ảnh khi số trang của PDF bằng số trang văn bản, để ảnh và chữ không lệch nhau. Nếu không thì hiện văn bản.

## 3. Khi nào chạy OCR
OCR chậm (khoảng 2–3 giây mỗi trang) nên chỉ dùng khi cần:
1. Trang có dưới 30 ký tự nhưng có ảnh hoặc nét vẽ: trang scan.
2. Trang có dưới 200 ký tự và ảnh phủ từ nửa trang: trang scan có in thêm số trang.
3. Trên 3% ký tự là loại không bao giờ có trong tiếng Việt Unicode (`®`, `¬`, `Ë`...): tài liệu dùng phông cũ TCVN3 hoặc VNI. Hình trang vẫn đúng nên đọc từ hình.

DOCX dùng phông cũ thì không có hình để đọc, nên hệ thống báo giảng viên chuyển phông hoặc xuất ra PDF.

## 4. Làm sạch
- **Thêm lại dấu cách** (`restore_spaces`): nhiều PDF chỉ chừa khoảng trống chứ không ghi dấu cách, nên "bộ nhớ" bị đọc thành "bộnhớ". Khe giữa hai chữ rộng hơn 0,15 cỡ chữ thì thêm dấu cách. Tiêu đề giãn chữ có hơn nửa số khe rộng nên được bỏ qua. Trên giáo trình C 322 trang, cách này sửa được 10.043 từ (8,6%).
- **Khôi phục thứ tự đọc** (`reading_order`): PDF xuất từ trình duyệt hay vẽ tiêu đề sau cùng. Trang một cột thì xếp các khối từ trên xuống; trang nhiều cột thì giữ nguyên.
- **Nối dòng:** PDF ngắt dòng ở lề phải. Dòng bắt đầu bằng chữ thường được nối vào dòng trước, trừ mục liệt kê và dòng mã nguồn.
- **Bỏ tiêu đề lặp:** thay số bằng `#` rồi đếm dòng đầu và dòng cuối của các trang; dòng lặp ở từ 60% số trang thì bỏ. Nếu giữ, từ "Giáo trình" có ở mọi trang sẽ làm nhiễu xếp hạng.

## 5. Xử lý nền
`pending → processing → ready` hoặc `failed` (kèm lý do).
- Tải lên xong trả lời ngay, OCR chạy ở luồng riêng, trang web không bị chậm.
- Trạng thái lưu trong CSDL, nên máy chủ tắt giữa chừng thì lần khởi động sau tự làm lại.
- Nhận việc bằng một câu `UPDATE ... WHERE status = 'pending'`, nên hai luồng không thể cùng xử lý một tệp.
- Ghi kết quả thì so cả số phiên bản lẫn đường dẫn tệp (`_finish`), để tài liệu bị xoá giữa chừng không ghi nhầm vào tài liệu tải lên sau.

## 6. Độ phức tạp
| Việc | Độ phức tạp |
|---|---|
| Làm sạch, nối dòng, phát hiện phông cũ | O(n) theo số ký tự |
| Bỏ tiêu đề lặp | O(P) theo số trang |
| Chia khối DOCX | O(n) |
| OCR | O(P / W), với W là số trang chạy song song |

Đo thực tế: 12 trang scan mất 28,5 giây với 3 luồng trên máy 4 nhân. Giáo trình Word 443 trang đổi sang PDF mất khoảng 1 phút, sau đó vẽ mỗi trang mất 0,1–0,3 giây.

## 7. Hạn chế
- OCR có thể sai dấu ở vài chữ (`mảng` thành `mắng`), vì vậy tìm kiếm không dấu rất cần thiết.
- Công thức toán, sơ đồ và chữ viết tay chưa đọc được. Chữ trong hộp văn bản (text box) của Word chưa được lấy.
- Đổi DOCX, PPTX sang PDF cần Windows có cài Microsoft Office. Máy khác thì chỉ có văn bản, và số trang của DOCX là số khối.
- Microsoft không khuyến nghị chạy Office trên máy chủ đông người dùng. Ở quy mô một lớp học, xử lý lần lượt từng tệp thì chấp nhận được.
- Word có thể tự tải ảnh hoặc mẫu mà tệp liên kết tới từ mạng, nên chỉ giảng viên và quản trị được tải tệp lên.
- Khi khoảng trắng tình cờ thẳng hàng, Tesseract có thể tưởng trang có hai cột và đảo thứ tự câu.

## 8. Câu hỏi vấn đáp có thể gặp
1. **Vì sao không OCR mọi trang cho đơn giản?** Chậm hơn hàng trăm lần và kém chính xác hơn lấy thẳng văn bản có sẵn.
2. **Vì sao OCR chạy nhiều luồng mà vẽ trang thì không?** Tesseract là tiến trình riêng nên chạy song song được; PyMuPDF không an toàn với đa luồng.
3. **Vì sao dùng 300 dpi?** Thử từ 150 đến 300 dpi đều đúng trên 99,8% với chữ 12pt; chọn 300 để chừa phần cho chữ nhỏ và bản scan xấu.
4. **Trang trắng thì sao?** Giữ lại với văn bản rỗng, để số trang khớp tệp gốc.
5. **Dữ liệu có gửi ra ngoài không?** Không. Tesseract chạy ngay trên máy chủ.
6. **Vì sao gửi ảnh mà không gửi luôn tệp PDF cho trình duyệt?** Người chỉ có quyền xem sẽ lấy được cả tệp, như vậy quyền tải không còn ý nghĩa.
7. **Nhiều người đọc cùng lúc thì sao?** PyMuPDF không an toàn với đa luồng nên mỗi thời điểm chỉ vẽ một trang, người khác chờ khoảng 0,1–0,3 giây.
8. **Vì sao ngưỡng thêm dấu cách là 0,15?** Dấu cách rộng khoảng 0,25 cỡ chữ, khe trong một từ gần bằng 0. Ngưỡng nằm giữa hai mức nên ít nhầm về cả hai phía.
9. **Vì sao không luôn xếp khối chữ từ trên xuống?** Trang hai cột sẽ bị trộn dòng của hai cột vào nhau.
10. **Xoá tài liệu đang xử lý rồi tải tệp khác lên thì sao?** SQLite cấp lại số của phiên bản vừa xoá, nên trùng số chưa chắc là cùng một tệp. Tên tệp trên đĩa là ngẫu nhiên, so thêm đường dẫn là phân biệt được. Không khớp thì bỏ kết quả, tệp mới vẫn chờ đến lượt.
