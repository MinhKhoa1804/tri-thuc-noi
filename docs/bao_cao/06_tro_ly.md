# Mô-đun trợ lý hỏi đáp có dẫn nguồn

Người trình bày: Nguyễn Đức Anh. Mã nguồn: `backend/app/modules/rag/`.

## 1. Bài toán

Trả lời câu hỏi của học viên chỉ dựa trên học liệu họ được phép xem, luôn kèm tài liệu và số trang. Học liệu không có thông tin thì phải nói rõ là không có.

Hỏi thẳng mô hình ngôn ngữ (LLM) thì không đạt được điều này: mô hình có thể bịa, và không chỉ ra được nguồn. Nhóm dùng kỹ thuật RAG: tìm các đoạn liên quan trước, rồi yêu cầu mô hình chỉ trả lời từ các đoạn đó.

```
câu hỏi ──► tìm theo vector ──┐
        └─► tìm bằng BM25 ────┴──► trộn hạng ──► 4 đoạn ──► LLM viết trả lời
        ──► lọc câu không căn cứ ──► kiểm tra chủ đề ──► trả lời + nguồn
```

**Phần dùng sẵn:** mô hình nhúng `multilingual-e5-small`; mô hình ngôn ngữ `qwen2.5:3b` chạy bằng Ollama ngay trên máy chủ, nên câu hỏi và học liệu không gửi ra ngoài. **Phần nhóm tự viết:** chia đoạn, kho vector, trộn hạng, dựng prompt và các bước chống bịa.

## 2. Cấu trúc dữ liệu

| Cấu trúc | Nội dung |
|---|---|
| `Chunk(chunk_id, version_id, page_no, text)` | Khúc nguyên văn của **một** trang, tối đa khoảng 800 ký tự |
| Ma trận N × 384 | Hàng i là vector đã chuẩn hoá của đoạn thứ i |
| Mảng N số nguyên | Mã phiên bản của từng hàng, để lọc quyền |
| Bảng `qa_logs` | Câu hỏi, câu trả lời, nguồn, đánh dấu của giảng viên |
| Bảng `conversations`, `conversation_turns` | Lượt hỏi nào thuộc cuộc trò chuyện nào; nội dung vẫn ở `qa_logs` |

## 3. Thuật toán

### 3.1. Chia đoạn

Tham lam: từ vị trí hiện tại, lấy điểm cuối câu xa nhất mà đoạn vẫn không quá 800 ký tự, tìm bằng tìm kiếm nhị phân. Hai đoạn liền nhau chồng lấn tối đa 150 ký tự để ý nằm ở chỗ cắt không bị đứt. Đoạn không vượt qua ranh giới trang nên số trang luôn đúng.

```
điểm_cuối = vị trí kết thúc của mọi câu trong trang
đầu = 0
lặp tới hết trang:
    cuối = điểm_cuối xa nhất không vượt quá đầu + 800      # tìm nhị phân
    nếu không có: cuối = khoảng trắng gần nhất trước giới hạn   # câu quá dài
    ghi đoạn [đầu, cuối)
    đầu = đầu câu đầu tiên trong 150 ký tự cuối của đoạn vừa ghi
```

Dấu chấm đứng sau chữ số không được coi là hết câu, để không cắt đôi "Chương 1. Tổng quan".

### 3.2. Tìm theo nghĩa

Cosine của hai vector đã chuẩn hoá bằng tích vô hướng của chúng. Hệ thống nhân ma trận với vector câu hỏi, gán −∞ cho đoạn người hỏi không được xem, rồi lấy k đoạn lớn nhất bằng `argpartition`.

Ví dụ hai chiều, câu hỏi q = (3; 4), chuẩn hoá thành (0,6; 0,8):

| Đoạn | Vector | Sau chuẩn hoá | Cosine với q |
|---|---|---|---|
| A | (6; 8) | (0,6; 0,8) | 0,36 + 0,64 = **1,00** |
| B | (4; 3) | (0,8; 0,6) | 0,48 + 0,48 = **0,96** |
| C | (−4; 3) | (−0,8; 0,6) | −0,48 + 0,48 = **0,00** |

Đoạn A cùng hướng với câu hỏi nên đạt điểm cao nhất, dù vector dài gấp đôi. `argpartition` chỉ đưa k phần tử lớn nhất về một phía, tốn O(N), rẻ hơn sắp xếp cả mảng O(N log N).

Mỗi lần thêm hoặc gỡ tài liệu, hệ thống tạo một ma trận mới rồi gán đè. Người đang tìm vẫn dùng trọn ma trận cũ nên không cần khoá.

### 3.3. Trộn hạng (Reciprocal Rank Fusion)

Điểm cosine và điểm BM25 khác thang đo nên không cộng thẳng được. RRF chỉ dùng thứ hạng:

```
điểm(đoạn) = 1 / (60 + hạng theo vector) + 1 / (60 + hạng theo BM25)
```

Ví dụ: đoạn X đứng thứ 1 theo vector và thứ 4 theo BM25 được 1/61 + 1/64 = 0,0320. Đoạn Y đứng thứ 2 ở cả hai được 1/62 + 1/62 = 0,0323, nên Y đứng trên X. Đoạn được cả hai cách tìm đánh giá cao sẽ thắng đoạn chỉ nổi bật ở một cách.

### 3.4. Bốn chốt chặn chống bịa

1. **Ngưỡng liên quan:** đoạn gần nhất có cosine dưới 0,76 thì từ chối, không gọi LLM.
2. **Nguồn có thật:** LLM phải điền số của các đoạn đã dùng vào khuôn JSON. Không nêu được đoạn có thật thì từ chối.
3. **Lọc câu không căn cứ:** mỗi câu phải có ít nhất 75% số từ nằm trong các đoạn đã dẫn hoặc trong câu hỏi, và mọi số từ hai chữ số trở lên phải có trong đó. Câu đầu tiên không đạt thì từ chối luôn.
4. **Đúng chủ đề:** tính độ phủ từ khoá của câu hỏi trong các đoạn đã dẫn, từ hiếm được tính nặng hơn, từ để hỏi như "là gì" thì bỏ:

```
độ phủ = Σ IDF(từ của câu hỏi có trong đoạn) / Σ IDF(mọi từ của câu hỏi)
độ phủ ≥ 0,6:  nhận
độ phủ < 0,6:  LLM đọc lại các đoạn và quyết định
```

Bước 4 trước đây luôn hỏi LLM. Nhóm đổi sau khi đo trên 24 cặp câu hỏi – đoạn văn soạn riêng:

| Cách kiểm tra | Nhận đúng | Từ chối đúng | Thời gian |
|---|---|---|---|
| Hỏi LLM | 11/15 | 6/9 | khoảng 11 giây |
| Độ phủ từ khoá, ngưỡng 0,6 | 13/15 | 7/9 | không đáng kể |

LLM vẫn được giữ làm phương án hai, vì câu hỏi dùng từ đồng nghĩa ("quicksort" thay cho "sắp xếp nhanh") có độ phủ thấp dù đoạn văn đúng. Ngưỡng 0,6 được chọn trên chính 24 cặp này nên bảng trên lạc quan hơn thực tế.

### 3.5. Hiện câu trả lời dần dần

Hiện ngay từng chữ mô hình viết ra thì có lúc phải rút lại, vì các chốt chặn có thể bỏ câu đó. Hệ thống chỉ gửi về những câu đã viết xong và đã qua kiểm tra:

```
khi mô hình viết thêm chữ:
    đọc phần JSON đã có: số các đoạn đã dùng, rồi câu trả lời
    nếu độ phủ của các đoạn đó < 0,6:  chưa hiện gì, chờ LLM kiểm tra ở cuối
    lấy các câu đã trọn vẹn, lọc câu không căn cứ, gửi về giao diện
```

Phần đã hiện luôn là phần đầu của câu trả lời cuối cùng.

## 4. Độ phức tạp

Gọi N là số đoạn, d = 384 là số chiều, m là số ứng viên (tối đa 50 mỗi bên), L là độ dài các đoạn được chọn.

| Bước | Thời gian |
|---|---|
| Chia đoạn | O(n) theo số ký tự, cộng O(log n) mỗi đoạn |
| Tìm k vector gần nhất | O(N·d + k log k) |
| Trộn hạng | O(m log m) |
| Lọc căn cứ, độ phủ | O(L) |
| LLM đọc và viết | Tỉ lệ với số token; chiếm gần hết thời gian |

## 5. Kết quả thử nghiệm

### 5.1. Khâu tìm đoạn văn

45 câu hỏi có trang đúng soạn trước, trên 18 học liệu, 456 trang:

| Cách tìm | Đứng đầu | Trong 3 kết quả | Trong 4 kết quả | Trong 5 kết quả |
|---|---|---|---|---|
| BM25 (theo trang) | 33 | 38 | 41 | 42 |
| Vector | 36 | 40 | 43 | 43 |
| **Kết hợp (RRF)** | **36** | **42** | **44** | **44** |

Kết hợp hai cách tốt hơn từng cách riêng. Đưa 4 đoạn cho LLM giữ được số câu tìm đúng như 5 đoạn, mà LLM đọc ít hơn.

### 5.2. Toàn bộ trợ lý

| | Lần 1: trước khi sửa | Lần 2 | Lần 3: bản hiện tại | 20 câu kiểm tra |
|---|---|---|---|---|
| Trả lời đúng, câu có trong học liệu | 27/45 (60%) | 30/45 (67%) | 31/45 (69%) | 11/16 (69%) |
| Dẫn đúng nguồn | 38/45 (84%) | 41/45 (91%) | 40/45 (89%) | 14/16 (88%) |
| Từ chối đúng, câu ngoài học liệu | 4/5 | 4/5 | 4/5 | 4/4 |
| Tổng số câu đúng | 31/50 (62%) | 34/50 (68%) | 35/50 (70%) | 15/20 (75%) |
| Thời gian mỗi câu, trung vị | 69 giây | 40 giây | 39 giây | 39 giây |

Các con số dựa trên điểm chấm tay: đọc từng câu và so với đáp án. Chấm tự động theo từ khoá cho kết quả cao hơn vài câu, vì không nhận ra câu dùng đúng từ mà sai nghĩa.

Lần 2 thay đổi ba điểm: LLM đọc 4 đoạn thay vì 5 và dẫn tối đa 3 nguồn; thêm bộ lọc căn cứ; so độ phủ trước khi hỏi LLM. Lần 3 sửa lỗi của bộ lọc phát hiện ở lần 2.

Nhận xét:

- **Tốc độ cải thiện rõ:** giảm từ 69 xuống 39 giây mỗi câu.
- **Tỉ lệ đúng chỉ tăng 4 câu,** chưa đủ để kết luận chắc chắn. Nhóm đã xem lỗi của lần 1 và lần 2 trước khi sửa, nên kết quả trên 50 câu này không còn hoàn toàn khách quan. Bộ 20 câu kiểm tra chưa từng dùng để chỉnh là căn cứ tốt hơn, và cho kết quả tương tự.
- **Nút thắt là LLM, không phải khâu tìm:** đoạn đúng có mặt ở 44/45 câu nhưng chỉ 31 câu được trả lời đúng.

### 5.3. Các kiểu sai còn lại

| Kiểu sai | Ví dụ |
|---|---|
| Hiểu sai đoạn văn | Nói tìm kiếm nhị phân trường hợp xấu nhất là O(n); nói ngược khi nào dùng `.` và `->` |
| Nêu thiếu ý | Chỉ kể hai cách chọn phần tử chốt |
| Từ chối nhầm | `calloc()` khác `malloc()` thế nào |
| Dùng kiến thức ngoài học liệu | Quy tắc tô màu của cây đỏ đen, học liệu chỉ nhắc tên |

## 6. Hạn chế và hướng phát triển

- Khoảng ba câu thì có một câu chưa đúng. Vì vậy giao diện luôn hiện đoạn gốc để người học đối chiếu, và giảng viên đánh dấu được câu sai.
- Các bước lọc so theo từ nên không phát hiện được câu dùng đúng từ mà sai nghĩa.
- 39 giây mỗi câu vẫn chậm. Máy có card đồ hoạ sẽ nhanh hơn và dùng được mô hình lớn hơn; đổi mô hình chỉ cần đặt biến `LLM_MODEL`.
- Mỗi câu hỏi được trả lời riêng, trợ lý chưa hiểu câu hỏi nối tiếp như "còn trường hợp xấu nhất thì sao".
- Tìm vector đang duyệt tuần tự cả kho. Khi có hàng trăm nghìn đoạn thì cần chỉ mục gần đúng như IVF hoặc HNSW.
