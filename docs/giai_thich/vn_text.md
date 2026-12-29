# Giải thích mô-đun xử lý tiếng Việt (`vn_text.py`)

Người trình bày: Ngô Đức Hải. Mã nguồn: `backend/app/modules/ingest/vn_text.py`.

## 1. Vì sao cần mô-đun này
Máy so sánh chuỗi theo mã ký tự, không theo hình dạng chữ. Văn bản lấy từ PDF, Word và bàn phím có thể *trông giống nhau* nhưng mã khác nhau, khi đó tìm kiếm sẽ không ra. Mô-đun đưa mọi văn bản về một dạng thống nhất trước khi tìm kiếm.

## 2. Các hàm
| Hàm | Vào → Ra | Dùng ở đâu |
|---|---|---|
| `fix_unicode` | `Thủy  Lợi` → `Thuỷ  Lợi` | Làm sạch nhưng giữ hoa/thường để hiển thị |
| `normalize` | `Kỹ Thuật  Lập` → `kỹ thuật lập` | So sánh chuỗi |
| `remove_accents` | `Đường đi` → `Duong di` | Tìm kiếm không dấu |
| `search_key` | `Nguyễn  An` → `nguyen an` | Lọc tài liệu, người dùng theo tên, gõ có dấu hay không đều được |
| `tokenize` | `Kỹ thuật lập trình!` → `[kỹ_thuật, lập_trình]` | Lập chỉ mục |
| `syllables` | `lập_trình` → `[lập, trình]` | Khớp theo âm tiết |

## 3. Ý tưởng chính
**NFC và NFD.** Chữ `ệ` có thể lưu thành 1 ký tự (NFC, dựng sẵn) hoặc 3 ký tự `e` + dấu nặng + dấu mũ (NFD, tổ hợp). Ta tách ra NFD để xử lý dấu, rồi ghép lại NFC để lưu.

**Vị trí dấu thanh.** `hòa` (kiểu cũ) và `hoà` (kiểu mới) là một từ. Ở dạng NFD, dấu thanh là ký tự riêng nên chỉ cần đổi chỗ nó ra sau nguyên âm thứ hai, với ba cặp `oa`, `oe`, `uy`. Nhóm chọn kiểu mới vì quy tắc đơn giản: dấu luôn nằm ở nguyên âm thứ hai của ba cặp này.

**Bỏ dấu.** Tách NFD, bỏ các ký tự loại `Mn` (dấu tổ hợp), ghép lại. Riêng `đ` là một chữ cái độc lập, NFD không tách được, nên phải thay bằng bảng.

**Tách từ.** Dùng thư viện `underthesea` (mô hình CRF) để biết `lập trình` là một từ. Đây là phần dùng thư viện; phần chuẩn hoá trước và sau do nhóm viết.

## 4. Độ phức tạp
Với văn bản dài `n` ký tự: `fix_unicode`, `normalize`, `remove_accents` đều duyệt chuỗi một số lần cố định nên là **O(n)** thời gian và bộ nhớ. `tokenize` xấp xỉ O(n); đo thử 32.500 ký tự hết khoảng 0,5 giây.

## 5. Hạn chế
- Tách từ có thể sai với công thức hoặc ký hiệu: `phức tạp O(n log n)` bị gộp thành `phức_tạp_o`. Vì vậy mô-đun tìm kiếm còn cần khớp theo từng âm tiết.
- Bỏ dấu làm mất nghĩa: `bán`, `bàn`, `bạn` đều thành `ban`. Vì vậy kết quả khớp có dấu cần được ưu tiên hơn.

## 6. Câu hỏi vấn đáp có thể gặp
1. **Vì sao không dùng thẳng `text.lower()`?** Vì không xử lý được khác biệt NFC/NFD và kiểu đặt dấu.
2. **Vì sao phải xử lý riêng chữ `đ`?** Vì Unicode coi `đ` là chữ cái riêng, không phải `d` cộng dấu.
3. **Vì sao cần tách từ?** Vì `lập trình` là một khái niệm; tách rời `lập` và `trình` sẽ khớp nhầm với `thành lập`, `quá trình`.
4. **Vì sao `quý` không bị đổi?** Vì dấu đã nằm trên `y`; quy tắc chỉ đổi khi dấu nằm trên `u` rồi tới `y`.
5. **`lru_cache` ở `_word_tokenizer` để làm gì?** Để chỉ nạp thư viện một lần (mất vài giây), và chỉ khi thực sự cần.
