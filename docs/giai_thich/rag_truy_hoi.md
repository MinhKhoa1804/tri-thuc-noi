# Chia đoạn, nhúng vector, kho vector

Người trình bày: Nguyễn Đức Anh. Mã: `backend/app/modules/rag/` (`chunking.py`, `embedding.py`, `vector_store.py`, `index.py`).

## 1. Ý tưởng

Tìm từ khoá (BM25) chỉ thấy trang có đúng từ đó. Trợ lý cần tìm theo **nghĩa**: hỏi "quicksort chậm nhất khi nào" phải ra đoạn viết "sắp xếp nhanh… trường hợp xấu nhất".

```
trang văn bản ──chia đoạn──► chunk ──mô hình nhúng──► vector 384 chiều ──► kho vector
câu hỏi ───────────────────────────mô hình nhúng──► vector 384 chiều ──► so với cả kho ──► k đoạn gần nhất
```

Mô hình nhúng là phần dùng thư viện. Chia đoạn và kho vector là phần nhóm tự viết.

## 2. Chia đoạn (`chunking.py`)

**Vì sao phải chia:** cả đoạn bị nén thành một vector. Đoạn quá dài thì nhiều ý trộn lẫn; đoạn quá ngắn thì thiếu ngữ cảnh để trả lời.

**Quy tắc**
- Không bao giờ vượt qua ranh giới trang, nên dẫn nguồn luôn đúng số trang.
- Chunk là khúc nguyên văn của trang, không ghép hay sửa chữ.
- Dài tối đa 800 ký tự. Phần đuôi dưới 50 ký tự được gộp vào chunk trước, nên chunk cuối có thể tới gần 850.
- Hai chunk liền nhau chồng lấn tối đa 150 ký tự, bắt đầu ở đầu câu nếu được.

**Thuật toán tham lam**
1. Tìm mọi điểm cuối câu (dấu `. ! ? …` rồi khoảng trắng, hoặc xuống dòng). Không tính dấu chấm sau chữ số, để không cắt đôi "Chương 1. Tổng quan".
2. Từ vị trí `start`, chọn điểm cuối câu xa nhất mà đoạn vẫn không quá 800 ký tự (tìm nhị phân).
3. Câu dài hơn cả 800 ký tự thì cắt ở khoảng trắng gần nhất.
4. `start` mới lùi lại tối đa 150 ký tự. Nếu phần chồng lấn khiến câu kế tiếp không còn chỗ thì bỏ chồng lấn.

**Độ phức tạp:** O(n) theo số ký tự để tìm cuối câu, cộng O(log n) cho mỗi chunk.

## 3. Mô hình nhúng (`embedding.py`)

Dùng `intfloat/multilingual-e5-small`: giấy phép MIT, khoảng 490 MB, 384 chiều, chạy trên CPU, không gửi dữ liệu ra ngoài.

- **Vì sao không dùng MiniLM như bản đặc tả đầu:** MiniLM chỉ đọc 128 token đầu. Một chunk 800 ký tự tiếng Việt dài khoảng 210–240 token (đã đo), nên gần nửa sau sẽ bị bỏ qua. E5 đọc được 512 token.
- **Tiền tố:** E5 được huấn luyện với `query: ` trước câu hỏi và `passage: ` trước đoạn văn, nên mã có hai hàm `encode_query` và `encode`.
- Mô hình chỉ nạp vào RAM khi dùng lần đầu.

## 4. Kho vector (`vector_store.py`)

**Cấu trúc dữ liệu:** ma trận N × 384, hàng i là vector của `chunks[i]`; thêm một mảng N số ghi mã phiên bản của từng hàng.

**Cosine:** cos(a, b) = (a · b) / (|a| |b|), đo góc giữa hai vector, không phụ thuộc độ dài. Chuẩn hoá mọi vector về độ dài 1 ngay khi thêm vào thì mẫu số bằng 1, chỉ còn tích vô hướng.

Ví dụ với câu hỏi q = (3, 4), chuẩn hoá thành (0,6; 0,8):

| Đoạn | Vector | Sau chuẩn hoá | Cosine với q |
|---|---|---|---|
| A | (6, 8) | (0,6; 0,8) | 0,36 + 0,64 = **1,00** |
| B | (4, 3) | (0,8; 0,6) | 0,48 + 0,48 = **0,96** |
| C | (−4, 3) | (−0,8; 0,6) | −0,48 + 0,48 = **0,00** |

**Tìm k đoạn gần nhất**

| Bước | Chi phí |
|---|---|
| Nhân ma trận với vector câu hỏi, ra điểm của mọi đoạn | O(N·d) |
| Đoạn người hỏi không được xem: gán điểm −∞ | O(N) |
| `argpartition` đưa k điểm lớn nhất về một phía | O(N) |
| Sắp xếp riêng k đoạn đó | O(k log k) |

Thêm hoặc gỡ một phiên bản phải chép lại ma trận: O(N·d). Việc này hiếm hơn tìm kiếm rất nhiều.

**Đa luồng:** mỗi lần sửa tạo một bản trạng thái mới rồi gán đè. Người đang tìm vẫn dùng trọn bản cũ, nên tìm kiếm không cần khoá.

## 5. Giữ khớp với CSDL (`index.py`)

- CSDL là bản gốc. Kho vector là bản sao, mất thì nhúng lại được. Cách đồng bộ dùng chung với BM25 (`library/index_sync.py`).
- Phiên bản mới được nhúng **trước** khi chuyển sang `ready`; bản cũ gỡ **sau** đó. Tài liệu không lúc nào biến mất.
- Tệp ghi kèm tên mô hình và cỡ chunk. Đổi một trong hai thì vector cũ bị bỏ và nhúng lại, vì vector của hai mô hình khác nhau không so được. Chỉ ghi tên thư mục mô hình, không ghi cả đường dẫn, nên chép dự án sang máy khác không phải nhúng lại.
- Máy chưa có mô hình: tệp vẫn xử lý xong, tìm từ khoá vẫn chạy. Có mô hình rồi khởi động lại thì tự nhúng bù.

## 6. Số đo

Đo trên máy Khoa (i7-7600U, không có card đồ hoạ rời):

| Việc | Kết quả |
|---|---|
| Nạp mô hình lần đầu | khoảng 18 giây; tiến trình dùng khoảng 1,2 GB RAM |
| Nhúng một chunk 800 ký tự | khoảng 160 ms |
| Nhúng một câu hỏi | khoảng 24 ms |
| Tìm trong 20.000 chunk | khoảng 1,5 ms |

**Chất lượng (thử sơ bộ):** 20 đoạn và 22 câu hỏi do Claude Code tự viết, cố ý hỏi bằng từ khác với bài.

| Cách tìm | Đoạn đúng đứng đầu | Trong 3 đoạn đầu | Trong 5 đoạn đầu |
|---|---|---|---|
| BM25 | 10/22 | 15/22 | 17/22 |
| Vector | 11/22 | 19/22 | 19/22 |
| Kết hợp (RRF) | 10/22 | 18/22 | 20/22 |

Bộ thử này quá nhỏ và không phải học liệu thật, **không dùng làm số liệu trong báo cáo**. Đo lại trên 18 học liệu công khai (456 trang), 45 câu hỏi có trang đúng soạn trước:

| Cách tìm | Trang đúng đứng đầu | Trong 3 đoạn đầu | Trong 4 đoạn đầu | Trong 5 đoạn đầu |
|---|---|---|---|---|
| BM25 (theo trang) | 33/45 | 38/45 | 41/45 | 42/45 |
| Vector | 36/45 | 40/45 | 43/45 | 43/45 |
| Kết hợp (RRF) | 36/45 | 42/45 | 44/45 | 44/45 |

Kết hợp tốt hơn từng cách riêng, và 4 đoạn đã đủ.

## 7. Hạn chế

- **Điểm cosine không tách được câu lạc đề.** Với E5, câu có đáp án đạt 0,78–0,90, câu không có đáp án vẫn đạt 0,76–0,85. Ngưỡng 0,35 trong cấu hình không chặn được câu nào. M-07 phải dựa thêm vào việc LLM tự từ chối, và chọn lại ngưỡng trên câu hỏi thật.
- Kém với từ viết tắt ("3NF") và câu hỏi không dấu ("con tro la gi"). Đây là chỗ BM25 bù được một phần.
- Tìm tuần tự cả kho: chi phí tăng tỉ lệ với số chunk. Hướng phát triển là chỉ mục gần đúng như IVF hoặc HNSW.

## 8. Câu hỏi vấn đáp có thể gặp

1. **Vì sao dùng cosine mà không dùng khoảng cách Euclid?** Cosine chỉ xét hướng. Khi vector đã chuẩn hoá thì |a − b|² = 2 − 2cos(a, b), nên hai cách cho cùng thứ tự.
2. **Vì sao cần chồng lấn?** Ý nằm ngay chỗ cắt sẽ bị chia đôi, không chunk nào chứa đủ. Chồng lấn giúp ít nhất một chunk giữ được câu trọn vẹn.
3. **Vì sao dùng `argpartition` thay vì sắp xếp?** Chỉ cần k phần tử lớn nhất: O(N) so với O(N log N).
4. **Vì sao không dùng FAISS?** Đề yêu cầu tự viết phần cốt lõi. Với quy mô môn học, tìm tuần tự vẫn chỉ mất vài mili giây.
5. **Sinh viên có thể nhận đoạn từ tài liệu không được xem không?** Không. Điểm của các đoạn đó bị gán −∞ trước khi chọn k đoạn, nên chúng không thể lọt vào kết quả.
6. **Vì sao lọc quyền trước khi chọn k, không lọc sau?** Lọc sau thì có thể cả k đoạn đều bị loại, người hỏi không nhận được gì dù có tài liệu phù hợp.
