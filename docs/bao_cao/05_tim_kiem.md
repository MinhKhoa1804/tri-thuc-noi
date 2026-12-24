# Mô-đun tìm kiếm toàn văn

Người trình bày: Trần Vũ Hưng. Mã nguồn: `backend/app/modules/search/`. Nhóm tự viết toàn bộ, không dùng thư viện tìm kiếm.

## 1. Bài toán

Cho một truy vấn tiếng Việt, có dấu hoặc không dấu, trả về k **trang** học liệu phù hợp nhất kèm đoạn trích tô từ khoá. Kết quả chỉ gồm tài liệu người tìm được phép xem.

Cách đơn giản nhất là đọc lại mọi trang ở mỗi lần tìm, tốn O(tổng số ký tự). Nhóm dùng chỉ mục ngược để chỉ đọc những trang có chứa từ cần tìm.

## 2. Cấu trúc dữ liệu

```
_postings : từ → { (phiên bản, trang) : số lần xuất hiện }
_pages    : (phiên bản, trang) → nội dung, độ dài
_versions : phiên bản → danh sách trang
```

`_postings` là chỉ mục ngược; `_versions` giúp gỡ nhanh một phiên bản. Cả ba là bảng băm, nên tra một từ, một trang hay một phiên bản đều tốn O(1) trung bình.

Mỗi trang được ghi theo bốn loại mục từ:

| | Có dấu | Bỏ dấu |
|---|---|---|
| Âm tiết | `sắp` | `~sap` |
| Từ ghép | `sắp_xếp` | `~sap_xep` |

Đổi lại, chỉ mục lớn hơn nhiều so với chỉ ghi âm tiết có dấu. Nhóm chấp nhận điều này để gõ không dấu vẫn tìm được, và để các trang OCR sai dấu không bị mất.

## 3. Thuật toán

### 3.1. Xếp hạng BM25

```
điểm(D, Q) = Σ w(q) · IDF(q) · f · (k1 + 1) / (f + k1 · (1 − b + b · |D| / avgdl))
IDF(q)     = ln((N − n(q) + 0,5) / (n(q) + 0,5) + 1)
```

Trong đó f là số lần từ q có trong trang D, |D| là độ dài trang, avgdl là độ dài trung bình, N là số trang, n(q) là số trang chứa q. So với TF-IDF, BM25 có hai cải tiến:

- **Bão hoà:** từ lặp 50 lần không đáng giá gấp 50 lần từ xuất hiện một lần.
- **Chuẩn hoá độ dài:** trang dài dễ chứa từ khoá hơn nên bị giảm điểm.

w(q) là trọng số nhóm thêm vào: người dùng gõ có dấu mà trang chỉ khớp dạng không dấu thì được 0,3 thay vì 1.

**Ví dụ tính tay.** Có ba trang, tìm từ "stack":

| Trang | Nội dung | Độ dài | f |
|---|---|---|---|
| 1 | stack stack queue | 3 | 2 |
| 2 | stack heap heap heap tree | 5 | 1 |
| 3 | queue tree | 2 | 0 |

- N = 3, có 2 trang chứa từ này nên IDF = ln((3 − 2 + 0,5) / (2 + 0,5) + 1) = 0,470.
- avgdl = (3 + 5 + 2) / 3 = 3,33.
- Trang 1: 0,470 · 2 · 2,5 / (2 + 1,5 · (0,25 + 0,75 · 3 / 3,33)) = **0,694**.
- Trang 2: 0,470 · 1 · 2,5 / (1 + 1,5 · (0,25 + 0,75 · 5 / 3,33)) = **0,384**.

Trang 1 đứng trên vì chứa từ này nhiều hơn và ngắn hơn. Một kiểm thử tự động so kết quả của chương trình với đúng ví dụ này.

### 3.2. Tìm k trang tốt nhất

```
điểm = bảng băm rỗng
với mỗi từ q của truy vấn:
    với mỗi (trang, f) trong _postings[q]:
        nếu người tìm không được xem trang: bỏ qua
        điểm[trang] += phần điểm của q
trả về k trang điểm cao nhất, chọn bằng heap
```

Quyền được lọc ngay khi cộng điểm. Nếu lấy k kết quả rồi mới lọc thì có thể không còn kết quả nào dù vẫn có trang phù hợp.

### 3.3. Truy vấn không dấu

Bộ tách từ không hiểu chữ không dấu, nên truy vấn không đi qua bộ tách từ. Hệ thống ghép thử mọi cụm 1–4 âm tiết liền nhau; cụm không phải từ thật thì không có trong chỉ mục nên không ảnh hưởng.

### 3.4. Đoạn trích

Hai con trỏ trượt trên danh sách vị trí khớp để tìm đoạn 200 ký tự chứa nhiều từ khoá **khác nhau** nhất. Mỗi con trỏ chỉ tiến nên mỗi vị trí được xét tối đa hai lần.

### 3.5. Giữ chỉ mục khớp với cơ sở dữ liệu

CSDL là dữ liệu gốc, chỉ mục là bản sao để tìm nhanh. Mỗi khi có thay đổi, hệ thống so tập phiên bản của hai bên:

```
cần có  = các phiên bản đang dùng, đọc từ CSDL
đang có = các phiên bản trong chỉ mục
gỡ các phiên bản thuộc  đang có − cần có
thêm các phiên bản thuộc cần có − đang có
```

Bản mới được thêm vào chỉ mục trước khi chuyển sang `ready`, bản cũ gỡ sau đó, nên tài liệu không biến mất trong lúc cập nhật. Tệp chỉ mục hỏng hoặc bị xoá thì dựng lại từ CSDL.

### 3.6. Nhiều người dùng cùng lúc

Luồng nền có thể thêm trang trong khi người khác đang tìm. Một khoá bảo vệ các bảng băm để không ai đọc phải trạng thái dở dang. Bước tách từ, tốn khoảng 34 ms mỗi trang, nằm ngoài khoá, nên người tìm không phải chờ.

## 4. Độ phức tạp

| Thao tác | Thời gian |
|---|---|
| Thêm hoặc gỡ một phiên bản có T từ | O(T) |
| Tìm kiếm | O(P + m log k), với P là tổng độ dài các danh sách trang được mở, m là số trang có điểm |
| Đoạn trích | O(độ dài trang) |
| Bộ nhớ | O(số cặp từ – trang) |

## 5. Kết quả thử nghiệm

### 5.1. Độ chính xác

Bộ thử: 456 trang của 18 học liệu; 30 truy vấn (15 có dấu, 15 không dấu), mỗi truy vấn ghi sẵn trang đúng **trước khi** chạy thử. MRR là trung bình của 1/hạng của trang đúng đầu tiên.

| Nhóm truy vấn | Hạng 1 | Trong 3 kết quả đầu | MRR |
|---|---|---|---|
| Có dấu (15) | 14 (93%) | 15 (100%) | 0,956 |
| Không dấu (15) | 13 (87%) | 15 (100%) | 0,933 |
| Tất cả (30) | 27 (90%) | 30 (100%) | 0,944 |

Ba truy vấn chưa đứng đầu: "hàng đợi mảng vòng" (hạng 3), "al-khwarizmi" (hạng 2, sau trang tài liệu tham khảo cũng chứa tên này) và "xoa nut trong cay" (hạng 2). Thời gian mỗi truy vấn qua API, trung vị: 38 ms.

### 5.2. Ảnh hưởng của tham số

Đo thêm bằng 45 câu hỏi đầy đủ, dài hơn truy vấn từ khoá:

| Cấu hình | 30 truy vấn: hạng 1 / MRR | 45 câu hỏi: hạng 1 / top 5 / MRR |
|---|---|---|
| **k1 = 1,5; b = 0,75 (đang dùng)** | 27 / 0,944 | 33 / 42 / 0,814 |
| k1 = 1,2 | 27 / 0,944 | 32 / 41 / 0,806 |
| k1 = 2,0 | 25 / 0,911 | 33 / 43 / 0,817 |
| b = 0,5 | 27 / 0,944 | 32 / 43 / 0,803 |
| b = 0 (không phạt trang dài) | 23 / 0,872 | 31 / 42 / 0,779 |
| Không dùng từ ghép | 26 / 0,917 | 35 / 44 / 0,838 |

Nhận xét:

- Chuẩn hoá độ dài có tác dụng rõ: bỏ đi thì mất 4 truy vấn ở hạng 1.
- Từ ghép giúp truy vấn ngắn, nhưng lại làm câu hỏi dài kém đi một chút. Chênh lệch chỉ 1–2 câu nên chưa đủ để kết luận.
- Đổi trọng số khớp không dấu từ 0 đến 1 thì kết quả của truy vấn có dấu không đổi. Bộ thử này không có lỗi OCR ở từ khoá nên chưa thấy được ích lợi của trọng số.

Nhóm giữ tham số mặc định, vì chỉnh theo một bộ thử nhỏ dễ thành chỉnh cho khớp bộ thử.

### 5.3. Tốc độ khi dữ liệu lớn

Trên 5.000 trang sinh ngẫu nhiên, mỗi trang 400 âm tiết: tìm khoảng 30 ms, nạp chỉ mục khi khởi động khoảng 6 giây.

## 6. Hạn chế và hướng phát triển

- Bộ truy vấn nhỏ và do nhóm soạn với sự hỗ trợ của AI từ chính học liệu, nên từ ngữ gần với tài liệu hơn truy vấn của người học thật.
- Chưa hiểu từ đồng nghĩa: "ngăn xếp" không ra trang chỉ viết "stack". Trợ lý bù phần này bằng tìm theo nghĩa.
- Chưa sửa lỗi gõ và chưa tìm chính xác cả cụm trong ngoặc kép.
- Chỉ mục nằm trong RAM của một tiến trình; quy mô lớn hơn thì cần chỉ mục trên đĩa.
