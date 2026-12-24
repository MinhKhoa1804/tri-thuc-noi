# Phụ lục

## Phụ lục A. Học liệu thử nghiệm

Các bài Wikipedia do nhiều tác giả viết, dùng theo giấy phép CC BY-SA 4.0. Sách của Beej dùng theo CC BY-NC-ND 3.0: giữ nguyên bản, chỉ dùng cho học tập.

| Tài liệu | Loại tệp | Học phần | Nguồn |
|---|---|---|---|
| Hướng dẫn lập trình C (Beej) | PDF | KTLT | github.com/tamnd/bgc-vi |
| C (ngôn ngữ lập trình) | PDF | KTLT | vi.wikipedia.org |
| Thuật toán | PDF | KTLT | vi.wikipedia.org |
| Chương trình con | DOCX | KTLT | vi.wikipedia.org |
| Đệ quy | PPTX | KTLT | vi.wikipedia.org |
| Thuật toán sắp xếp | DOCX | KTLT | vi.wikipedia.org |
| Sắp xếp nhanh | PDF | KTLT | vi.wikipedia.org |
| Tìm kiếm nhị phân | PDF | KTLT | vi.wikipedia.org |
| Độ phức tạp thuật toán | PPTX | CTDL | vi.wikipedia.org |
| Danh sách liên kết | PDF | CTDL | vi.wikipedia.org |
| Ngăn xếp | DOCX | CTDL | vi.wikipedia.org |
| Hàng đợi | PDF | CTDL | vi.wikipedia.org |
| Cây tìm kiếm nhị phân | PDF | CTDL | vi.wikipedia.org |
| Bảng băm | PDF | CTDL | vi.wikipedia.org |
| Cơ sở dữ liệu | PDF | CSDL | vi.wikipedia.org |
| SQL | PDF | CSDL | vi.wikipedia.org |
| Đại số quan hệ | PDF (scan) | CSDL | vi.wikipedia.org |
| Dạng chuẩn 3 | PDF (scan) | CSDL | vi.wikipedia.org |

Địa chỉ đầy đủ, tác giả và phần nhóm đã chỉnh sửa ở từng tệp nằm trong `backend/data/seed/hoc_lieu/danh_sach.csv`.

## Phụ lục B. Hai mươi câu kiểm tra trợ lý

Đây là bộ câu hỏi chưa từng dùng để chỉnh hệ thống. Cột "Đạt" là điểm chấm tay. Câu trả lời đầy đủ ở `backend/data/seed/ket_qua_kiem_tra.csv`; 50 câu của bộ chính nằm ở `ket_qua_lan_3.csv` cùng thư mục.

| STT | Câu hỏi | Đáp án | Đạt | Ghi chú |
|---|---|---|---|---|
| 1 | Dùng toán tử nào để truy cập một trường của struct? | Toán tử chấm (.). | Không | Nói ngược: dấu chấm dùng cho struct, mũi tên dùng cho con trỏ |
| 2 | Khai báo void ở chỗ danh sách đối số của hàm có nghĩa là gì? | Hàm không nhận đối số nào. | Có | Đúng; trang 38 cũng nói ý này nhưng không có trong danh sách trang đúng soạn trước |
| 3 | Lập trình viên thường gọi nút đầu tiên và nút cuối cùng của danh sách liên kết là gì? | Nút đầu là head, nút cuối là tail. | Có |  |
| 4 | Sắp xếp đếm phân phối có độ phức tạp thế nào? | Tuyến tính, khi các khoá nhận hữu hạn giá trị trong khoảng cho trước. | Có |  |
| 5 | Sắp xếp trộn và sắp xếp nhanh dựa trên tư tưởng nào? | Chia để trị. | Có | Đúng ý, lẫn một từ tiếng nước ngoài |
| 6 | Cây AVL do ai đưa ra và vào năm nào? | Georgy Adelson-Velsky và Evgenii Landis, năm 1962. | Có |  |
| 7 | Nút mới được chèn vào vị trí nào trong cây tìm kiếm nhị phân? | Trở thành một nút lá. | Không | Nhầm với phép xoá |
| 8 | Ban đầu ngôn ngữ SQL có tên là gì? | SEQUEL (Structured English Query Language). | Không | Không nêu SEQUEL |
| 9 | SQL được ANSI thừa nhận là tiêu chuẩn vào năm nào? | Năm 1986. | Có |  |
| 10 | Lệnh COMMIT dùng để làm gì? | Lưu lại những thay đổi trong giao dịch. | Có |  |
| 11 | Điều kiện để hợp hai quan hệ R và S là gì? | R và S phải khả hợp. | Không | Từ chối nhầm |
| 12 | Khi nào dùng được hàm băm hoàn hảo? | Khi mọi khoá đều được biết trước khi tạo bảng. | Có |  |
| 13 | RAID trong máy chủ cơ sở dữ liệu dùng để làm gì? | Lưu trữ ổn định, phục hồi dữ liệu khi có đĩa bị lỗi. | Có |  |
| 14 | FIFO trong hàng đợi nghĩa là gì? | First In First Out, vào trước ra trước. | Không | Tự mâu thuẫn: nêu cả vào trước ra sau |
| 15 | Trường hợp xấu nhất, sắp xếp nhanh có độ phức tạp bao nhiêu? | O(n²). | Có | Đúng, máy chấm không nhận ra ký hiệu toán |
| 16 | Thuật toán Euclid tìm ước số chung lớn nhất có độ phức tạp gì? | Logarit, O(log n). | Có |  |
| 17 | Thuật toán Kruskal dùng để làm gì? | Học liệu không có thông tin này. | Có |  |
| 18 | Docker dùng để làm gì? | Học liệu không có thông tin này. | Có |  |
| 19 | Khoá ngoại trong cơ sở dữ liệu là gì? | Học liệu không có thông tin này. | Có |  |
| 20 | Thẻ div trong HTML dùng để làm gì? | Học liệu không có thông tin này. | Có |  |

## Phụ lục C. Cài đặt và chạy

Cần có: Python 3.12, Node.js 20 trở lên, Ollama. Các lệnh dưới đây chạy trong PowerShell.

```
cd backend
py -V:3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy ..\.env.example .env
powershell -ExecutionPolicy Bypass -File scripts\setup_ocr.ps1
.venv\Scripts\python.exe scripts\setup_embedding.py     # khoảng 490 MB
ollama pull qwen2.5:3b                                 # khoảng 1,9 GB
.venv\Scripts\python.exe scripts\seed.py                # tài khoản giả lập
uvicorn app.main:app
```

Mở cửa sổ thứ hai cho giao diện, rồi vào http://localhost:5173:

```
cd frontend
npm install
npm run dev
```

Tạo lại dữ liệu thử nghiệm và số liệu trong báo cáo, khi máy chủ đang chạy:

```
.venv\Scripts\python.exe scripts\load_samples.py        # nạp 18 học liệu
.venv\Scripts\python.exe scripts\evaluate.py search     # vài giây
.venv\Scripts\python.exe scripts\evaluate.py ask        # 35-60 phút
pytest                                                 # kiểm thử tự động
```

Sao lưu và phục hồi:

```
.venv\Scripts\python.exe scripts\backup.py --out E:\sao_luu
.venv\Scripts\python.exe scripts\restore.py E:\sao_luu\<tên tệp>.zip   # tắt máy chủ trước
```
