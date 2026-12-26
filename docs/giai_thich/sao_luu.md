# Giải thích sao lưu và phục hồi dữ liệu

Người trình bày: Nguyễn Lê Minh Khoa. Mã nguồn: `backend/app/core/backup.py`, `backend/app/core/instance_lock.py`, hai lệnh trong `backend/scripts/`.

## 1. Cách dùng (trong thư mục `backend`)
```powershell
.venv\Scripts\python.exe scripts\backup.py                      # tạo bản sao lưu, không cần tắt máy chủ
.venv\Scripts\python.exe scripts\backup.py --out E:\sao_luu     # lưu sang ổ khác (nên làm)
.venv\Scripts\python.exe scripts\restore.py --check <tệp.zip>   # chỉ kiểm tra
.venv\Scripts\python.exe scripts\restore.py <tệp.zip>           # phục hồi, phải tắt máy chủ trước
```

## 2. Trong bản sao lưu có gì
| Có | Không có, và lý do |
|---|---|
| CSDL: tài khoản, học phần, quyền, văn bản đã trích xuất, nhật ký | Chỉ mục tìm kiếm, kho vector: dựng lại được từ CSDL |
| Tệp học liệu gốc và tệp đính kèm thông báo, kèm bản PDF để xem của DOCX và PPTX | Mô hình AI: tải lại được bằng script |
| `manifest.json`: mã băm SHA-256 của từng tệp | `.env`: chứa khoá bí mật, phải cất riêng |

## 3. Các bước sao lưu
1. Chụp CSDL bằng API sao lưu của SQLite, được một bản nhất quán dù máy chủ đang ghi.
2. Chép những tệp học liệu mà bản chụp nhắc tới, vừa chép vừa tính mã băm.
3. Giải nén lại ra chỗ tạm để kiểm tra, đạt thì mới đặt tên chính thức. Vì vậy không bao giờ có bản sao lưu dở dang.

Độ phức tạp: O(tổng dung lượng). Đọc theo khối 1 MB nên không tốn RAM theo cỡ tệp.

## 4. Các bước phục hồi
1. Kiểm tra bản sao lưu: đủ tệp, đúng mã băm, CSDL nguyên vẹn, đủ cột. Sai thì dừng, chưa đụng tới gì.
2. Sao lưu dữ liệu hiện tại thành `truoc-phuc-hoi-....zip` để còn quay lại được.
3. Thêm các tệp học liệu.
4. Xoá chỉ mục cũ.
5. Thay tệp CSDL bằng một thao tác đổi tên.
6. Dọn các tệp học liệu chỉ thuộc dữ liệu trước đó.

## 5. Câu hỏi vấn đáp có thể gặp
1. **Sao không chép thẳng tệp `app.db`?** Đang chép mà máy chủ ghi thì bản chép nửa cũ nửa mới, có thể hỏng.
2. **Vì sao chụp CSDL trước, chép tệp sau?** Tệp tải lên sau lúc chụp chỉ là thừa. Làm ngược lại thì CSDL có thể nhắc tới tệp chưa được chép.
3. **Mất điện giữa lúc phục hồi thì sao?** Trước bước 5, CSDL vẫn là bản cũ. Sau bước 5, dữ liệu mới đã đủ. Đổi tên tệp là thao tác nguyên tử nên không có trạng thái nửa chừng.
4. **Vì sao phải xoá chỉ mục?** Chỉ mục nhận ra tài liệu bằng số hiệu phiên bản. Số 5 của hôm nay và số 5 của bản sao lưu có thể là hai tài liệu khác nhau, giữ lại thì trợ lý trích nhầm nội dung.
5. **Làm sao biết máy chủ đang chạy?** Máy chủ giữ một khoá tệp suốt thời gian chạy, lệnh phục hồi không lấy được khoá thì dừng. Máy chủ bị tắt đột ngột thì hệ điều hành tự nhả khoá.
6. **Mã băm có chống được kẻ xấu sửa bản sao lưu không?** Không, vì danh sách mã băm nằm cùng tệp. Nó chỉ phát hiện hỏng hóc. Chống sửa đổi thì cần chữ ký số.
7. **Hạn chế?**
   - Bản sao lưu không mã hoá, ai có tệp cũng đọc được dữ liệu, nên phải cất nơi an toàn.
   - Mặc định lưu cùng ổ đĩa với dữ liệu; phải dùng `--out` hoặc `BACKUP_DIR` để chống hỏng ổ.
   - Chưa tự chạy theo lịch và chưa tự xoá bản cũ.
   - Chỉ hỗ trợ SQLite; PostgreSQL thì dùng `pg_dump`.
