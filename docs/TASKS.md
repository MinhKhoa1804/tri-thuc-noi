# Bảng việc — Nhóm 3

Trạng thái: `todo` → `doing` → `review` → `done`. Chỉ nhóm trưởng (cùng Claude Code review) đổi sang `done` và merge.
Mã `M-xx`: chức năng. `W-xx`: dữ liệu, báo cáo, slide. `G-xx`: góp ý sau khi dùng thử. `AG-xx`: giao cho Antigravity.

## Ai làm việc nào
Ghi theo lịch sử commit, các lần gộp nhánh và `docs/AI_USAGE.md`. Khoa, Hưng, Đức Anh đều làm cùng Claude Code.

| Người làm | Đã làm | Còn phải làm |
|---|---|---|
| Nguyễn Lê Minh Khoa (nhóm trưởng) | M-01 đến M-15; W-01 đến W-06; AG-01 đến AG-07 (điều phối Antigravity); thử và sửa lỗi G-05, G-07; rà soát toàn bộ và năm việc đầu của đợt cải thiện 2026-12-29 | Đọc lại mã các mục còn `review`; điền trang bìa, slide 1 |
| Trần Vũ Hưng | G-05 phần đầu: trả lời hiện dần, lịch sử trò chuyện, gợi ý theo học phần, làm lại phần nhìn; G-07: menu tài khoản, sáng/tối, hồ sơ; G-02: bốn vai trò; G-08: hướng dẫn sử dụng, nút hiện mật khẩu, báo khi tạo xong bộ ôn tập; G-01: mở máy chủ qua Internet, cài như ứng dụng; G-09: bảy việc cải thiện; G-10: theo dõi học tập ở trang Thống kê (chờ Khoa xem lại) | Đọc lại mã các mục đã làm và ghi thêm vào cột cuối `docs/AI_USAGE.md` |
| Nguyễn Đức Anh | G-05 phần sau: giữ cuộc trò chuyện khi sang trang khác, mỗi người một câu đang chờ; G-06: thông báo và giao việc | |
| Ngô Đức Hải | Chưa có việc nào được ghi nhận | Phần còn lại của G-07 |

Người làm khác với người *trình bày* mô-đun khi bảo vệ; người trình bày ghi ở từng mục `M-xx`. Bảng tự đánh giá đóng góp ở chương 12 của báo cáo do từng người tự điền.

**Thứ tự nên làm cho Hải:** tải ảnh đại diện lên → chụp lại ảnh minh hoạ (đều ở G-07). Mỗi việc làm trên một nhánh `feat/hai-<việc>`, xong thì mở yêu cầu gộp để Khoa xem lại.

## Mốc
| Mốc | Tuần | Cần có |
|---|---|---|
| 1 | 2 | Đặc tả, thiết kế dữ liệu, sơ đồ mô-đun, phân công (`docs/DAC_TA_TUAN2.md`) |
| 2 | 5 | Chức năng 1–4 chạy được (học liệu, tải lên/OCR, tìm kiếm, RAG) — demo 10 phút |
| 3 | 8 | Đủ chức năng bắt buộc, dữ liệu thử nghiệm, kết quả kiểm thử |
| 4 | 10 | Sản phẩm cuối, báo cáo 35–45 trang, slide |

---

## Việc lập trình — Khoa + Claude Code (giai đoạn tuần 1–5)
Cột cuối là người sẽ trình bày mô-đun khi bảo vệ.

### M-01 · Đăng nhập JWT + phân quyền — `review` · trình bày: Khoa
`auth/`: băm mật khẩu, `/auth/login`, `/auth/me`, dependency `current_user`, `require_role()`.

### M-02 · CRUD học phần/chương/tài liệu, tải lên, phiên bản, quyền xem/tải — `review` · trình bày: Khoa
Kèm hàm `library.permissions.allowed_version_ids(db, user) -> set[int]` cho search và rag dùng.

### M-03 · `vn_text.py` (normalize, remove_accents, tokenize) — `review` · trình bày: Hải
Xong khi `pytest tests/test_vn_text.py` xanh. **Làm đầu tiên — search và rag phụ thuộc.**

### M-04 · `extract.py` PDF/DOCX/PPTX + OCR tiếng Việt, tác vụ nền cập nhật `status` — `review` · trình bày: Hải

### M-05 · `bm25.py`: chỉ mục ngược, BM25, không dấu, snippet, lưu/đọc đĩa — `review` · trình bày: Hưng
Xong khi `pytest tests/test_bm25.py` xanh và `/api/search` trả kết quả thật.

### M-06 · `chunking.py`, `embedding.py`, `vector_store.py` — `review` · trình bày: Đức Anh
Giải thích: `docs/giai_thich/rag_truy_hoi.md`. Máy mới phải chạy `scripts/setup_embedding.py` một lần.

### M-07 · `llm.py` (Ollama), `pipeline.py`, `/api/ask`, lưu QaLog — `review` · trình bày: Đức Anh
Đã xong, chờ Khoa đọc lại mã. Trợ lý trả JSON gồm nguồn và câu trả lời, rồi tự kiểm tra lại đoạn đã dẫn. Đo thử trên 22 câu mới: dẫn đúng trang 10/12, từ chối đúng 9/10, trung vị 22 giây mỗi câu. Giải thích và hạn chế: `docs/giai_thich/rag_tra_loi.md`.

### M-08 · `analytics/`: ba API `/stats/*`, gom câu hỏi thành chủ đề — `review` · trình bày: Khoa
Đã xong, chờ Khoa đọc lại mã. Đã thử với trang Thống kê thật (AG-06). Giải thích, số đo và hạn chế: `docs/giai_thich/analytics.md`.

### M-09 · Nối giao diện với máy chủ thật — `review` · trình bày: Khoa
`npm run dev` dùng máy chủ thật, `npm run dev:mock` dùng dữ liệu giả; demo trên Render vẫn dùng dữ liệu giả. Đã thử trọn luồng trên trình duyệt: tải lên, phân quyền, đọc, tìm, hỏi trợ lý, xem lại, thống kê.

### M-10 · Sao lưu và phục hồi dữ liệu — `review` · trình bày: Khoa
`scripts/backup.py`, `scripts/restore.py`, lõi ở `core/backup.py`. Đã diễn tập phục hồi với máy chủ thật. Giải thích và hạn chế: `docs/giai_thich/sao_luu.md`.

### M-11 · Trang đọc giống bản gốc — `review` · trình bày: Hải
Trang đọc hiện ảnh trang gốc, có nút chuyển sang văn bản. DOCX, PPTX đổi sang PDF bằng Office trên máy chủ (`ingest/office.py`), nhờ đó DOCX có số trang thật. Máy không có Office thì hiện văn bản như trước.

### M-12 · Ôn tập: thẻ ghi nhớ và câu trắc nghiệm (N2) — `review` · trình bày: Đức Anh
Mô-đun `study`, trang Ôn tập. Giảng viên sinh bộ theo chương, duyệt rồi công bố. Giải thích và hạn chế: `docs/giai_thich/on_tap.md`.

### M-13 · Tóm tắt theo chương (N2) — `review` · trình bày: Đức Anh
Mỗi bộ ôn tập mới có thêm bản tóm tắt theo mục, dẫn số trang (`study/summary.py`: TextRank chọn câu, LLM viết gọn). Bộ sinh trước đó không có tóm tắt, muốn có thì sinh lại.

### M-14 · Quản trị người dùng, lớp, học phần; tự đổi mật khẩu — `review` · trình bày: Khoa
`auth/admin.py`, trang Quản trị và Đổi mật khẩu. Đổi mật khẩu hoặc khoá tài khoản thì phiên cũ hết hiệu lực ngay. Giải thích: `docs/giai_thich/auth.md`.

### M-15 · Nhập danh sách lớp từ Excel — `review` · trình bày: Khoa
`auth/roster.py`, `components/RosterImport.jsx`. Xem trước rồi mới ghi, trả về tệp tài khoản để phát cho lớp. Cần cài thêm `openpyxl` (đã có trong `requirements.txt`). Giải thích: `docs/giai_thich/auth.md`.

---

## Dữ liệu thử nghiệm và báo cáo — Khoa + Claude Code

### W-01 · Thu thập 10–20 học liệu công khai (PDF, DOCX, PPTX, có ít nhất 2 bản scan) kèm nguồn và giấy phép — `review`
### W-02 · 30 truy vấn tìm kiếm mẫu (có dấu và không dấu) kèm tài liệu/trang mong đợi — `review`
### W-03 · Bộ 50 câu hỏi có đáp án và trang nguồn (chức năng nâng cao N3), có 5 câu học liệu không trả lời được — `review`
### W-04 · Viết phần báo cáo về từng mô-đun — `review`

### W-05 · Viết các chương còn lại, ảnh giao diện, ghép tệp Word — `review`
- Khoa điền các ô `[...]`: trang bìa và bảng đóng góp (chương 12).

### W-06 · Slide bảo vệ (`docs/slide/Slide_Nhom_3.pptx`) — `review`
- 14 slide chính (khoảng 14 phút, gồm demo) và 3 slide dự phòng. Lời nói nằm trong phần ghi chú của từng slide.
- Khoa điền lớp, giảng viên ở slide 1; nạp học liệu mẫu bằng `scripts/load_samples.py` trước khi demo.

---

## Góp ý ngày 2026-12-26

Làm mục nào cũng phải sửa theo báo cáo, slide và `docs/giai_thich/` nếu có liên quan.

### G-01 · Dùng được từ máy khác (web thật, rồi tới app) — `done` · người làm: Hưng
Khoa giao lại cho Hưng ngày 2026-12-26: đặt máy chủ ở máy của Hưng, mở qua Internet. Đã gộp vào `main` (yêu cầu gộp số 5). Cách dùng: `docs/MAY_CHU.md`.
- **Đã làm:** máy chủ phục vụ luôn giao diện (một địa chỉ); một lệnh để bật, `chay_may_chu.ps1`; chặn dò mật khẩu; tìm và đổi mật khẩu mẫu. Mật khẩu mẫu đã đổi trên dữ liệu thật. Hưng đã mở qua Tailscale và dùng được từ điện thoại bằng 4G ngày 2026-12-26.
- **Cài như ứng dụng** (nhánh `feat/hung-cai-ung-dung`): tên, biểu tượng ở `frontend/public/ung-dung.webmanifest`; nút "Cài ứng dụng" trong menu tài khoản (`frontend/src/install.js`). Chrome xác nhận đủ điều kiện cài. Mất mạng hoặc máy chủ tắt thì không mở được; chưa làm phần dùng ngoại tuyến.
- **Claude Code xem lại ngày 2026-12-26** trên bản sao dữ liệu: gửi 20 lần sai cùng lúc chỉ lọt 10, các cách đọc trộm tệp đã thử đều không được, đổi đủ 24 mật khẩu mẫu.
- **Còn lại:** thử khi nhiều người dùng cùng lúc, nên làm trước buổi bảo vệ. Hưng đã cài được trên điện thoại thật ngày 2026-12-26.

### G-02 · Bốn vai trò: quản trị viên tối cao, đồng quản trị viên, giảng viên, học viên — `done` · người làm: Hưng
Đã gộp vào `main` (yêu cầu gộp số 4). Claude Code đã thử phân quyền, chuyển quyền và dữ liệu cũ có 3 quản trị viên, đều đúng. Giải thích: mục 3 của `docs/giai_thich/auth.md`.
- **Đã chốt:** đồng quản trị viên (`co_admin`) làm được mọi việc như quản trị viên tối cao (`admin`), trừ thêm, sửa, khoá, xoá, đổi vai trò của quản trị viên khác và chuyển quyền tối cao.
- **Chuyển quyền:** chỉ cho đồng quản trị viên đang hoạt động, phải nhập lại mật khẩu; người chuyển thành đồng quản trị viên.
- **Mật khẩu:** chỉ lưu dạng băm nên không ai xem lại được, kể cả quản trị viên tối cao; chỉ đặt lại mật khẩu mới.
- **Còn lại:** nếu quản trị viên tối cao quên mật khẩu thì chưa có cách lấy lại trong ứng dụng. Ảnh trang Quản trị trong báo cáo chưa chụp lại.

### G-03 · Giao diện tài liệu PDF, Word, PowerPoint sau khi tải lên — `done` (Khoa, ở M-11)
- **Hiện có:** đã làm ở M-11, trang đọc hiện đúng trang gốc. Word và PowerPoint cần Microsoft Office trên máy chủ Windows; người xem không cần cài gì. Máy chủ của Hưng có Word và PowerPoint (Office Professional Retail), đã thử chuyển thật một tệp mỗi loại ngày 2026-12-27.
- **Chưa cần làm:** máy chủ không có Office (ví dụ Linux) thì chỉ hiện chữ. Chỉ khi chuyển sang máy như vậy mới phải thêm LibreOffice. Khoa xem lại trên bản thật, chỗ nào chưa ổn thì ghi vào đây.

### G-04 · Lấy tài liệu từ trang học liệu khác — bỏ, không làm
**Khoa đã chốt ngày 2026-12-27:** bỏ mục này, giảng viên tự tải tài liệu lên như hiện nay. Nội dung dưới đây giữ lại để tham khảo.
- **Hiện có:** chỉ nhận tệp tải lên từ máy, có ô ghi giấy phép và nguồn.
- **Hướng làm:** thêm "Nhập từ đường link" cho nguồn mở, tự ghi nguồn và giấy phép; trang cần đăng nhập hoặc có bản quyền thì chỉ lưu đường link. Phải chặn link trỏ vào mạng nội bộ của máy chủ.
- **Cần Khoa chốt:** danh sách trang muốn lấy.
- **Ý kiến của Hưng ngày 2026-12-26:** không cần mục này.

### G-05 · Trang Hỏi trợ lý còn đơn điệu — `done` · người làm: Hưng, Đức Anh
**Hưng:** đã gộp vào `main` từ nhánh `feat/hung-hoi-tro-ly`. Câu trả lời hiện dần từng câu đã kiểm tra; lịch sử trò chuyện riêng từng người; gợi ý theo học phần; làm lại phần nhìn; sửa nhãn "Chế độ mock". Giải thích: mục 6–7 của `docs/giai_thich/rag_tra_loi.md`.

**Đức Anh:** sửa tiếp trên nhánh `feat/ducanh-hoi-tro-ly`, cũng đã gộp: sang trang khác rồi quay lại vẫn còn cuộc trò chuyện; mỗi người chỉ có một câu đang chờ. Đã thử với `qwen2.5:3b` thật khi ghép vào nhánh menu tài khoản: 2 câu trong học liệu trả lời đúng nguồn, 1 câu ngoài học liệu bị từ chối.

**Khoa:** thử lại trên máy của mình ngày 2026-12-26, cũng với `qwen2.5:3b`: chữ hiện dần theo câu, rời trang rồi quay lại vẫn còn cuộc trò chuyện, hỏi tiếp khi câu trước chưa xong thì được báo đợi. Còn lại, không do phần này: câu "Sắp xếp nhanh là gì?" (có trong danh sách gợi ý) bị mô hình dừng giữa câu, gọi theo cách cũ cũng vậy.

Dưới đây là góp ý ban đầu:
- **Hiện có:** khung chat, 4 câu gợi ý cố định, trích dẫn bấm được. Rời trang là mất hội thoại; phải chờ xong cả câu mới hiện chữ.
- **Hướng làm:** hiện chữ dần khi trợ lý đang viết, lưu lịch sử hội thoại, gợi ý câu hỏi theo học phần, làm lại phần nhìn.
- **Lỗi thấy khi kiểm tra:** cửa sổ rộng khoảng 1200 px, nhãn "Chế độ mock" đè lên mục "Thư viện" trên thanh đầu trang (bản demo).
- **Cần Khoa góp ý thêm** sau khi dùng bản thật.

### G-07 · Menu tài khoản, chế độ sáng/tối, hồ sơ — `done` · người làm: Hưng, phần còn lại: Hải
**Hưng:** đã gộp vào `main` từ nhánh `feat/hung-menu-tai-khoan`. Ảnh đại diện ở góc phải thanh đầu trang mở ra: hồ sơ, đổi mật khẩu, giao diện (Sáng, Tối, Theo máy), đổi tài khoản, đăng xuất.
- **Đã quyết:** người dùng chỉ tự sửa email, điện thoại, giới thiệu; họ tên, vai trò, lớp do quản trị viên quản lý. Trang Quản trị chưa hiện email, điện thoại.
- **Khoa xem lại ngày 2026-12-26 và sửa 2 lỗi:** đổi sang tài khoản không được vào trang đang mở (ví dụ từ Quản trị sang học viên) thì về Thư viện thay vì báo "Không có quyền truy cập"; dòng dẫn số trang ở Ôn tập khó đọc khi bật chế độ tối.
- **Còn lại (`todo`, Hải):** tải ảnh đại diện lên; chụp lại ảnh minh hoạ trong báo cáo và slide vì thanh đầu trang đã đổi. Chụp ở chế độ Sáng, sau khi các mục khác đã xong.

### G-08 · Hướng dẫn sử dụng, nút hiện mật khẩu, báo khi tạo xong bộ ôn tập — `done` · người làm: Hưng
Đã gộp vào `main` (yêu cầu gộp số 4). Claude Code đã xem lại, nút hiện mật khẩu và thông báo chạy đúng.
- **Đã sửa ở khung hướng dẫn** (yêu cầu gộp số 6, gộp ngày 2026-12-27): (1) ở trang Hỏi trợ lý, khung chuyển lên trên nên không che ô nhập và nút Gửi; (2) đã tự sang trang khác thì "Bỏ qua" hoặc "Kết thúc" giữ nguyên trang đang mở; (3) viền và bóng đã hiện. Đã đo trên các cỡ màn hình máy tính và điện thoại; Claude Code thử lại trên trình duyệt, đều đúng.
- **Hướng dẫn** (`components/Guide.jsx`): mỗi bước mở đúng trang đang nói tới, nút "Đã rõ" sang bước sau, bước cuối là "Kết thúc". Học viên 6 bước, giảng viên 8, quản trị viên 9. Tự hiện một lần cho mỗi tài khoản trên mỗi trình duyệt; mở lại từ menu tài khoản. Thêm hoặc đổi tên trang thì sửa danh sách `STEPS`.
- **Thông báo** (`components/StudyNotifier.jsx`): chỉ báo cho người tạo, trên trình duyệt đã tạo, ở bất kỳ trang nào.
- **Chưa làm:** video hướng dẫn.

### G-06 · Thông báo và giao nhiệm vụ gấp — `done` · người làm: Đức Anh
Trước đây giao cho Hải; Đức Anh nhận làm ngày 2026-12-26. Khoa xác nhận ngày 2026-12-27. Đã gộp vào `main` ngày 2026-12-27 từ nhánh `feat/ducanh-thong-bao`. Claude Code đã thử quyền gửi, quyền tải tệp, thứ tự tin khẩn và giao diện trên bản sao dữ liệu, đều đúng. Giải thích: `docs/giai_thich/thong_bao.md`.
- **Người gửi:** hai loại quản trị viên gửi cho mọi người, từng lớp, từng người; giảng viên gửi cho học viên lớp mình phụ trách; học viên chỉ nhận.
- **Tin gồm:** tiêu đề, yêu cầu cụ thể, hạn, tệp đính kèm, nhãn "Khẩn", người nhận. Thiếu yêu cầu, hạn hoặc người nhận thì không gửi được; có bước xem lại trước khi gửi.
- **Tin khẩn:** có nhãn "Khẩn" cạnh tiêu đề, nằm trên đầu danh sách cho tới khi người nhận hoàn thành; hạn gần đứng trước.
- **Người nhận:** chuông báo số tin chưa đọc, nút "Đã nhận" và "Đã hoàn thành". Người gửi xem được ai chưa đọc, ai chưa xong.
- **Không làm:** gửi email; gửi theo khoa/phòng.
- **Còn lại:** ảnh thanh đầu trang trong báo cáo và slide chưa có chuông; chụp lại cùng lúc với ảnh ở G-07 (Hải).

---

## Rà soát toàn bộ ngày 2026-12-29 — `review` · Khoa + Claude Code
Thử trên bản sao dữ liệu: 6.238 yêu cầu sai kiểu cho 4 loại người dùng, tệp hỏng, mất mạng, hết phiên, 21 địa chỉ trang ở 5 bề ngang màn hình, mô hình thật. Phần lớn lỗi cũ ở AG-01 đến AG-07, G-05, G-07, G-08 được thử lại qua giao diện hoặc kiểm thử tự động, chưa thấy lỗi nào tái diễn. Chưa thử được: điện thoại thật, nhiều người hỏi trợ lý cùng lúc với mô hình thật.

**Đã sửa ở máy chủ** (kiểm thử: `tests/test_robustness.py`):
1. Số quá lớn trong địa chỉ và ký tự hỏng trong dữ liệu gửi lên gây lỗi 500; nay báo `422`.
2. Bấm lưu hồ sơ lần đầu hai lần liền thì lỗi 500.
3. Gõ `HV03` hoặc `Hv03` không đăng nhập được; đổi hoa thường còn được thêm lượt thử mật khẩu.
4. Tìm người dùng ở trang Quản trị không nhận tên gõ không dấu.
5. Chép dự án sang thư mục hoặc máy khác thì phải nhúng lại cả thư viện, tài liệu mới tải lên phải chờ.
6. Câu hỏi không có chữ nào (chỉ `?`, biểu tượng) vẫn chiếm mô hình 30–60 giây.

**Đã sửa ở giao diện:** bấm nhanh "Trang sau" chỉ sang một trang; xoá người dùng, lớp, học phần đang mở form thì form còn lại; mất mạng khi đang tải tệp hiện lỗi tiếng Anh; "Tải lên thành công" hiện lại khi tải lại trang; hộp tải lên có thể xoá phần đã nhập; điện thoại tự viết hoa tên đăng nhập; thanh đầu trang xuống dòng ở màn hình hẹp 320px.

**Logo Học viện:** vẽ lại bằng nét vector, đặt ở thanh đầu trang và trang đăng nhập (`docs/brand/README.md`).

## Cải thiện sau rà soát, việc 1–5 — `review` · Khoa + Claude Code
Đã thử trên trình duyệt với bản sao dữ liệu (học viên, giảng viên, quản trị viên; màn hình máy tính và cỡ điện thoại). Vuốt trang mới thử bằng thao tác giả lập, chưa thử trên điện thoại thật.
1. **Giữ bộ lọc Thư viện:** bộ lọc nằm trên địa chỉ trang (`/?course_id=2&q=...`), nên mở tài liệu rồi quay lại, tải lại trang hay gửi đường dẫn đều giữ nguyên. Bấm "Thư viện" trên thanh đầu trang thì về danh sách đầy đủ.
2. **Đọc tiếp:** Thư viện và trang chi tiết có nút "Đọc tiếp trang N". Lật trang bằng phím ← → hoặc vuốt ngang. Chỉ nhớ khi người đọc đã lật trang; đọc tới trang cuối hoặc tài liệu có phiên bản mới thì thôi nhớ.
3. **Nút "Thử lại"** ở mọi trang tải dữ liệu, dùng chung `components/LoadError.jsx`. Mục không tồn tại hoặc không được xem thì không có nút, vì thử lại cũng vậy.
4. **Hết phiên:** trang đăng nhập báo "Phiên đăng nhập đã hết hạn", đăng nhập lại thì về đúng trang đang mở. Tự đăng xuất thì không hiện.
5. **Tiến độ ôn tập:** nhớ thẻ đã thuộc và các câu trắc nghiệm đã trả lời; bộ thẻ thay đổi thì bắt đầu lại.

Việc 2 và 5 lưu trong trình duyệt, riêng từng tài khoản (`src/progress.js`), nên đổi máy thì bắt đầu lại.

### G-09 · Cải thiện sau rà soát, việc 6–12 — `done` · người làm: Hưng
Chạy `git pull` trước để có việc 1–5, rồi làm trên nhánh `feat/hung-cai-thien`. Có thể tách thành nhiều yêu cầu gộp nhỏ. Việc 11 và 12 liên quan tới bảo mật nên làm trước và cần có kiểm thử.

6. **Thư viện lọc ngay khi gõ**, không cần bấm "Lọc". Trang Quản trị đã làm vậy (`AdminPage.jsx`, chờ 250 ms sau lần gõ cuối). Bộ lọc nằm trên địa chỉ: dùng `changeFilters` trong `LibraryPage.jsx`, đừng tạo `useState` riêng. Gõ tiếng Việt có dấu không được mất chữ.
7. **Báo lỗi nhập liệu bằng tên ô tiếng Việt** thay cho tên trong mã như `license_note`. Sửa ở `backend/app/core/errors.py`, một bảng tên dùng chung.
8. **Đóng hộp thoại bằng phím Esc:** hộp tải lên (`LibraryUploadModal.jsx`), hộp xác nhận xoá (`LibraryDetailPage.jsx`), khung hướng dẫn (`Guide.jsx`). Đang gửi hoặc đã nhập dở trong hộp tải lên thì không đóng làm mất phần đã nhập.
9. **Cảnh báo khi tải lên tệp đã có trong thư viện.** Mã nhận dạng tệp đã lưu sẵn ở cột `sha256` của `document_versions`. Chỉ cảnh báo, người dùng vẫn được tải lên. Chỉ nêu tên tài liệu mà người đó có quyền xem, để không lộ tài liệu riêng tư của người khác.
10. **Nút hiện mật khẩu ở trang Đổi mật khẩu**, dùng lại cách làm ở trang đăng nhập.
11. **Giới hạn số lần thử mật khẩu** ở `/auth/password` và `/admin/transfer`, dùng lại `auth/login_guard.py`. Đếm riêng với đăng nhập, để người khác gõ sai ở trang đăng nhập không khoá chức năng này.
12. **Cách lấy lại mật khẩu cho quản trị viên tối cao.** Hiện quên là không vào được, vì không ai khác đặt lại được. Đề xuất: một tệp lệnh trong `backend/scripts` chạy trên máy chủ, hỏi mật khẩu mới ngay trên cửa sổ lệnh. Không thêm trang web hay API cho việc này, không ghi mật khẩu vào mã hoặc nhật ký. Ghi cách dùng vào `docs/MAY_CHU.md`.

- **Đã làm** (Hưng, 2026-12-29): cả bảy việc, 388 kiểm thử đạt, thử trên bản sao dữ liệu.
  - Việc 9 cảnh báo cả khi tải phiên bản mới. Cần https hoặc `localhost`, nơi khác thì không cảnh báo nhưng vẫn tải lên được.
  - Việc 11: `/auth/password` và `/admin/transfer` đếm chung với nhau, tách khỏi đăng nhập.
  - Việc 12: `backend/scripts/dat_lai_admin.py`, cách dùng ở `docs/MAY_CHU.md`.
- **Chưa thử:** gõ mật khẩu ở việc 12 trên cửa sổ lệnh thật (mới giả lập phần gõ); giao diện trên điện thoại thật.

**Xong khi:** toàn bộ `pytest` đạt; đã thử trên trình duyệt ở cỡ máy tính và điện thoại; ghi vào `docs/AI_USAGE.md`; API có đổi thì sửa `docs/API_CONTRACT.md`. Thử trên bản sao dữ liệu, không thử trên máy chủ mọi người đang dùng.

---

### G-10 · Theo dõi học tập ở trang Thống kê — `review` · người làm: Hưng
Hưng đề xuất: biết học viên nào đã làm bài, giảng viên nào đã giao việc gì.
- **Đã làm:** trang Thống kê có thêm mục **Kết quả ôn tập** (từng bộ: ai đã làm, mấy điểm, ai chưa làm) và **Việc đã giao** (ai giao, việc gì, hạn, bao nhiêu người đã xong). Học viên làm hết trắc nghiệm thì kết quả tự gửi về máy chủ, lỗi mạng thì có nút gửi lại.
- **Ai thấy gì:** giảng viên chỉ thấy bộ mình tạo và việc mình giao; quản trị viên thấy tất cả, trừ nội dung và tên người nhận của việc do người khác giao (giữ quy tắc của G-06).
- **Cần Khoa và Đức Anh xem:** phần này sửa vào mô-đun `analytics` và `study`; thêm bảng `study_attempts`, tự tạo khi bật máy chủ.
- **Chưa có:** gắn một bộ ôn tập vào thông báo để giao đúng bộ đó; tải kết quả ra Excel. Ảnh trang Thống kê trong báo cáo chưa có hai mục mới.

---

## Việc của Antigravity — Khoa điều phối, Claude Code xem lại

### AG-01 · Khung giao diện, lớp gọi API, dữ liệu giả, trang đăng nhập — `done`
- **Được sửa:** `frontend/**`
- **Làm:**
  - `frontend/src/api.js`: hàm `login, me, listCourses, listDocuments, uploadDocument, search, ask, listQaLogs, flagQaLog, stats*`, đúng `docs/API_CONTRACT.md`; cờ `USE_MOCK = true` lấy dữ liệu từ `src/mocks/`; lưu token vào `localStorage`, gắn header `Authorization`.
  - `src/mocks/`: dữ liệu giả hợp lệ theo contract (3 học phần, 8 tài liệu, tên người giả).
  - Bố cục chung (thanh điều hướng, ẩn mục theo vai trò), trang `/login`, CSS gọn gàng, đáp ứng điện thoại.
- **Kiểm tra:** `npm install && npm run build` không lỗi; `npm run dev` mở được mọi trang.
- **Ghi chú bàn giao:**
  - Đã dựng `frontend/src/api.js` (`USE_MOCK = true`, token `localStorage`, header `Authorization: Bearer`), bộ mock trong `frontend/src/mocks/` (3 học phần, 8 tài liệu, 3 tài khoản giả `admin`/`gv01`/`hv01` mật khẩu `123`), `AuthContext.jsx`, `components/Layout.jsx` (ẩn mục `Xem lại câu hỏi` và `Thống kê` với vai trò `student`, có menu thu gọn mobile), `pages/LoginPage.jsx` và `styles.css`.
  - Đã áp dụng nhận diện thương hiệu **Tri Thức Nội** theo `docs/brand/README.md`: chép `logo.webp` sang `frontend/public/logo.webp`, cập nhật favicon & `<title>` trong `index.html`, logo 34px + nền `--brand-navy` trên thanh điều hướng, logo 120px + khẩu hiệu trên trang đăng nhập, khai báo biến `:root` (`--brand-navy`, `--brand-blue`, `--brand-cyan`, `--brand-white`, `--brand-bg`) và style `<mark>` cyan nhạt; không có mã màu viết cứng trong JSX.
  - Đã chạy `npm.cmd install && npm.cmd run build` xanh (`dist/logo.webp` đã có), kiểm tra `npm.cmd run dev` trả HTTP 200 cho cả 6 route và smoke-test các hàm mock trong `api.js`; nhánh `ag/AG-01`, chưa merge vào `main`.
- **Yêu cầu sửa** (Claude Code review ngày 2026-12-24, đã tái hiện khi nối backend thật):
  1. **Hết phiên giữa chừng mà giao diện vẫn như đang đăng nhập.** Khi API trả 401, `request()` xoá token nhưng `AuthContext` vẫn giữ `user`, nên mọi thao tác sau đó đều lỗi. Cần báo cho `AuthContext` (ví dụ `api.js` cho đăng ký hàm `onUnauthorized`) để đặt `user = null` và về `/login`. Đăng nhập sai (`/auth/login` trả 401) không được kích hoạt việc này. Nhánh mock cũng phải xử lý như vậy.
  2. **Server tạm ngắt là bị đăng xuất.** `hydrateSession` xoá token với mọi loại lỗi. Chỉ xoá khi `err.status === 401`; lỗi mạng hoặc 5xx thì giữ token, hiện thông báo "Không kết nối được máy chủ" và nút "Thử lại".
  3. **Mất tham số trên địa chỉ sau khi đăng nhập.** Mở `/search?q=quicksort` lúc chưa đăng nhập, đăng nhập xong chỉ về `/search`. `ProtectedRoute` cần lưu cả `location.search`.
  4. **Nâng thư viện có lỗ hổng bảo mật:** `react-router-dom@7`, `vite@8`, `@vitejs/plugin-react` bản mới nhất (đã thử: build được với mã hiện tại). Giữ React 18.
  - Kiểm tra lại: `npm.cmd install`, `npm.cmd run build` không lỗi, `npm.cmd audit` báo 0 lỗ hổng, thử tay mục 1–3.
- **Kết quả sửa sau review:**
  - (1) Thêm `onUnauthorized(handler)` trong `api.js`; gọi ở cả nhánh `request()` và `requireMockUser()` khi gặp `401` (bỏ qua `/auth/login`); `AuthContext` đăng ký handler để xoá `user` và đẩy về `/login`.
  - (2) `hydrateSession` chỉ xoá token khi `err.status === 401`; lỗi mạng/5xx giữ token, hiện `"Không kết nối được máy chủ"` kèm nút `"Thử lại"` trong `ProtectedRoute`.
  - (3) `ProtectedRoute` lưu đầy đủ `location.pathname + location.search + location.hash` vào `state.from`.
  - (4) Đã nâng `react-router-dom@^7.18.8`, `vite@^8.4.5`, `@vitejs/plugin-react@^6.4.0` (giữ React `^18.3.1`); `npm.cmd run build` xanh (484ms), `npm.cmd audit` báo **0 lỗ hổng**, đã kiểm tra nhánh mock và nhánh fetch thật cho các ca 401/500/mạng và route `/search?q=quicksort`.

### AG-02 · Trang Thư viện học liệu — `done`
- **Được sửa:** `frontend/src/pages/Library*.jsx`, `frontend/src/components/**`, `frontend/src/mocks/**`, `frontend/src/styles.css`, `frontend/src/App.jsx` (chỉ thay Placeholder AG-02 và thêm route chi tiết), `frontend/src/api.js` (chỉ thêm hàm theo contract v0.2: `getDocument`, `updateDocument`, `deleteDocument`, `uploadVersion`, `downloadDocument`, `setAccess`, `listClasses`; cập nhật nhánh mock tương ứng)
- **Làm:** cây học phần → chương bên trái; danh sách tài liệu (tiêu đề, tác giả, loại, phiên bản, trạng thái xử lý); lọc; trang chi tiết có lịch sử phiên bản, nút tải; form tải lên (giảng viên) gồm tệp PDF/DOCX/PPTX, học phần, chương, tác giả, loại, căn cứ được phép sử dụng.
  - **Đọc lại `docs/API_CONTRACT.md` (đã lên v0.2)**, đặc biệt `DocumentDetail`, `AccessRule`, `Class` và danh sách mã lỗi.
  - **Form cấp quyền** ở trang chi tiết: chọn vai trò hoặc lớp, đánh dấu được xem / được tải; bỏ "xem" thì tự bỏ "tải"; lưu bằng `setAccess`. Tài liệu mới mặc định riêng tư, nên sau khi tải lên phải nhắc giảng viên cấp quyền.
  - **Sửa thông tin, xoá, tải phiên bản mới:** các nút này và form cấp quyền chỉ hiện khi `can_manage = true`. Xoá phải hỏi lại, nêu tên tài liệu.
  - **Nút tải** chỉ hiện khi `can_download = true`. API cần header `Authorization` nên không dùng được thẻ `<a href>` thường: gọi fetch, lấy blob rồi tạo liên kết tạm; tên tệp lấy từ `Content-Disposition` (dạng `filename*=utf-8''...`).
  - Hiện nguyên văn thông báo `detail` khi API báo lỗi (409, 413, 415, 422). Giờ hiển thị theo giờ máy người dùng.
- **Kiểm tra:** `npm.cmd run build`; thao tác được với mock ở cả ba vai trò; `npm.cmd audit` 0 lỗ hổng.
- **Ghi chú bàn giao:**
  - Đã cập nhật mock v0.2 (`classes.js`, `documents.js` UTC `Z`, `versions[]`, `access[]`, `owner_id`) và bổ sung đủ 7 hàm v0.2 trong `api.js` (`listClasses`, `getDocument`, `updateDocument`, `deleteDocument`, `uploadVersion`, `downloadDocument` dùng `fetch` + `Authorization` + bóc `filename*=utf-8''...`, `setAccess`), tính quyền `can_download`/`can_manage` động theo cả 3 vai trò.
  - Đã dựng `LibraryPage.jsx` (cây học phần → chương, lọc từ khoá/loại/trạng thái, tải lên), `LibraryDetailPage.jsx` (lịch sử phiên bản, tải từng bản, sửa/xoá có xác nhận tên tài liệu, tải phiên bản mới, nhắc cấp quyền khi tài liệu riêng tư) và các component `DocumentMeta.jsx`, `AccessEditor.jsx` (bỏ "xem" tự bỏ "tải"), `LibraryUploadModal.jsx`; thay Placeholder AG-02 và thêm route `/documents/:id` trong `App.jsx`, không có mã màu cứng trong JSX.
  - Kiểm tra: `npm.cmd run build` xanh (270ms), `npm.cmd audit` báo 0 lỗ hổng, dev server HTTP 200 cho cả 7 route, kiểm thử Node ESM cho cả 3 vai trò (`hv01`, `gv01`, `admin`), mã lỗi 403/404/413/415/422 và bóc `Content-Disposition` UTF-8 đều xanh; nhánh `ag/AG-02`, chưa merge vào `main`.
- **Kết quả review** (Claude Code, 2026-12-24, chạy với mock và backend thật): đạt, đã gộp. Claude Code sửa luôn các lỗi nhỏ, Antigravity lưu ý cho các trang sau:
  1. Bấm nhanh nhiều học phần thì câu trả lời cũ về sau đè lên kết quả mới. Mọi trang gọi API theo lựa chọn của người dùng phải bỏ qua câu trả lời không còn mới nhất (xem `latestFetch` trong `LibraryPage.jsx`).
  2. Quy tắc phân quyền chưa lưu bị mất khi sửa thông tin hoặc thêm phiên bản. Không đồng bộ lại form từ props khi người dùng đang nhập.
  3. Thông báo "riêng tư" vẫn hiện sau khi đã cấp quyền.
  4. Thông báo kết quả nằm đầu trang trong khi nút ở cuối trang: dùng lớp `alert-sticky`.
  5. Tệp tải về ở chế độ mock có đuôi `.pdf` nhưng là văn bản nên không mở được: đổi sang `.txt`.

### AG-03 · Trang Tìm kiếm — `done`
- **Được sửa:** `frontend/src/pages/Search*.jsx`, `frontend/src/components/**`, `frontend/src/styles.css`, `frontend/src/App.jsx` (chỉ thay Placeholder AG-03)
- **Làm:** ô tìm kiếm, lọc theo học phần; kết quả hiện tiêu đề, số trang, điểm, snippet (render `<mark>` an toàn — chỉ cho phép thẻ `mark`).
- **Ghi chú bàn giao:**
  - Đã dựng `SearchPage.jsx` (ô tìm kiếm, lọc theo học phần, gợi ý nhanh, đồng bộ `q`/`course_id` qua URL search params, dùng bộ đếm `latestFetch` bỏ qua phản hồi cũ theo lưu ý review AG-02, hiện tiêu đề, số trang, điểm và snippet) và `SafeSnippet.jsx` (render `<mark>` an toàn bằng React node thuần, không dùng `dangerouslySetInnerHTML`, chặn cả `<mark onclick=...>`).
  - Đã thay Placeholder AG-03 trong `App.jsx` và bổ sung CSS responsive theo biến `:root` Tri Thức Nội; không sửa `api.js`/`mocks/**`, không có mã màu cứng trong JSX.
  - Kiểm tra: `npm.cmd run build` xanh (198ms), quét JSX không có `dangerouslySetInnerHTML` hay mã màu cứng, unit-test `parseMarkSegments` (nested/unclosed/stray/XSS) và mock `api.search` đều xanh; nhánh `ag/AG-03`, chưa merge vào `main`.
- **Kết quả review** (Claude Code, 2026-12-24, chạy với mock và backend thật): đạt, đã gộp. Hiển thị snippet an toàn, đúng quyền, bỏ qua phản hồi cũ đúng cách. Claude Code sửa luôn 4 lỗi nhỏ, Antigravity lưu ý cho các trang sau:
  1. Xoá ô tìm rồi đổi học phần thì vẫn hiện kết quả của từ khoá cũ trong khi ô trống. Kết quả trên màn hình phải luôn khớp với ô nhập và bộ lọc.
  2. Khi có lỗi, trang hiện cùng lúc thông báo lỗi và "Không tìm thấy kết quả". Có lỗi thì không kết luận gì về kết quả.
  3. Ô nhập không giới hạn độ dài theo contract (`q` tối đa 200 ký tự): dùng `maxLength`.
  4. Ghi "10 kết quả" trong khi còn nhiều hơn, vì API chỉ trả `k` kết quả đầu. Đã tăng lên 20 và ghi rõ "20 kết quả khớp nhất".

### AG-04 · Trang Hỏi trợ lý — `done`
- **Được sửa:** `frontend/src/pages/Ask*.jsx`, `frontend/src/components/**`, `frontend/src/styles.css`, `frontend/src/App.jsx` (chỉ thay Placeholder AG-04)
- **Làm:** giao diện chat; câu trả lời hiện số nguồn `[1]` bấm được → khung trích dẫn (tài liệu, trang, đoạn gốc); khi `found=false` hiện kiểu thông báo khác; trạng thái đang trả lời.
- **Theo contract v0.4:**
  - Câu hỏi tối đa 500 ký tự (`maxLength`). Trợ lý chạy trên CPU nên một câu có thể mất hàng chục giây: phải hiện trạng thái đang trả lời và khoá nút gửi.
  - `[i]` trong `text` ứng với `citations[i-1]`. Chỉ biến `[i]` thành nút khi có nguồn tương ứng; `a[1]` (dấu ngoặc dính liền sau chữ) là mã chương trình, giữ nguyên.
  - `text` và `quote` là văn bản thuần: giữ xuống dòng, không render HTML.
  - Lỗi `503` (trợ lý bận hoặc chưa bật): hiện nguyên `detail` và giữ câu hỏi trong ô để gửi lại.
- **Ghi chú bàn giao:**
  - Đã dựng `AskPage.jsx` (chat, lọc học phần, câu hỏi mẫu cho cả `found=true`/`false`, `textarea` `maxLength={500}` kèm bộ đếm, khoá nút gửi và hiện trạng thái đang trả lời trên CPU, dùng `latestFetch` bỏ qua phản hồi cũ khi làm mới hội thoại, lỗi 503/mạng hiện nguyên `detail` và giữ câu hỏi trong ô, bubble `found=false` tách biệt kiểu cảnh báo), `AnswerText.jsx` (văn bản thuần giữ xuống dòng, không HTML, chỉ biến `[i]` có nguồn tương ứng và không dính sau chữ/số/gạch dưới như `a[1]` thành nút) và `CitationPanel.jsx` (tài liệu, số trang, đoạn trích gốc giữ xuống dòng).
  - Đã thay Placeholder AG-04 trong `App.jsx` và thêm CSS responsive dùng biến `:root` Tri Thức Nội; không sửa `api.js` (`USE_MOCK = true`), không thêm thư viện, không có mã màu cứng hay `dangerouslySetInnerHTML`.
  - Kiểm tra: `npm.cmd run build` xanh (1.11s), unit-test `parseAnswerSegments` (`[1][2]`, `a[1]`, `arr[2]`, `mảng[1]`, `[0]`, `[3]`, XSS, `\n`) và mock `api.ask` (`found=true` có 2 nguồn, `found=false` 0 nguồn) đều đạt; nhánh `ag/AG-04`, chưa merge vào `main`.
- **Kết quả review** (Claude Code, 2026-12-24, chạy với mock và backend thật, LLM giả): đạt, đã gộp. Văn bản thuần an toàn, lỗi 503 giữ câu hỏi, không lặp lại lỗi của AG-02 và AG-03. Claude Code sửa luôn 4 lỗi nhỏ, Antigravity lưu ý cho các trang sau:
  1. Trên điện thoại, bấm `[1]` thì khung trích dẫn đổi ở ngoài tầm nhìn. Nội dung thay đổi do người dùng bấm phải nằm trong màn hình: cuộn tới nó.
  2. Phím Enter gửi luôn khi bộ gõ đang ghép chữ: phải kiểm tra `event.nativeEvent.isComposing`.
  3. Ô nhập bị `disabled` trong lúc chờ nên mất con trỏ: dùng `readOnly`.
  4. `m[2][1]` bị hiểu thành nguồn `[1]`.

### AG-05 · Script dữ liệu giả — `done`
- **Được sửa:** `backend/scripts/seed.py`, `backend/data/seed/**`
- **Làm:** tạo bảng (`Base.metadata.create_all`) và chèn người dùng giả (1 admin, 3 giảng viên, 20 học viên, mật khẩu ghi trong `backend/data/seed/README.md`), 3 lớp, 3 học phần kèm chương. Chạy lại không bị nhân đôi.
- **Kiểm tra:** `python scripts/seed.py` chạy 2 lần liên tiếp không lỗi.
- **Ghi chú bàn giao:**
  - Đã viết `backend/scripts/seed.py` tái sử dụng trực tiếp `create_tables`, `SessionLocal`, `engine`, `hash_password` và `Role`; tạo idempotent 24 người dùng giả (`1 admin`, `3 lecturer`, `20 student`), 3 lớp (`KTLT-01`, `CTDL-01`, `CSDL-01`), 3 học phần (`KTLT`, `CTDL`, `CSDL`) kèm 10 chương và gắn thành viên lớp không trùng lặp. Mật khẩu dev ghi tại `backend/data/seed/README.md`.
  - Đã chạy `D:\Tri_thuc_noi\backend\.venv\Scripts\python.exe scripts\seed.py` 2 lần liên tiếp trong `D:\Tri_thuc_noi_ag\backend`: cả 2 lần đều báo `24 người dùng, 3 lớp học, 3 học phần, 10 chương`, kiểm tra lại `class_members = 26` và `verify_password` xanh cho cả 3 vai trò. Không cài thư viện mới, không commit `app.db`; nhánh `ag/AG-05`, chưa merge vào `main`.
- **Kết quả review** (Claude Code, 2026-12-24, chạy với CSDL tạm và API thật): đạt, đã gộp. Chạy lặp không nhân đôi, đăng nhập và phân quyền theo lớp đúng. Claude Code sửa 1 lỗi, Antigravity lưu ý cho các script sau:
  1. Chuyển kết quả ra tệp thì `print` báo `UnicodeEncodeError` với chữ Việt: gọi `sys.stdout.reconfigure(encoding="utf-8")` trước khi in.

### AG-06 · Trang Xem lại câu hỏi (giảng viên) + Thống kê — `done`
- **Được sửa:** `frontend/src/pages/Review*.jsx`, `frontend/src/pages/Stats*.jsx`, `frontend/src/components/**`, `frontend/src/styles.css`, `frontend/src/App.jsx` (chỉ thay Placeholder AG-06), `frontend/package.json`, `frontend/package-lock.json`
- **Làm:** bảng QaLog lọc theo học phần/đã đánh dấu, nút đánh dấu sai + ghi chú + câu trả lời đúng; trang thống kê với biểu đồ lượt truy cập theo ngày, top tài liệu, top chủ đề (được thêm thư viện `recharts`).
- **Theo contract v0.4:**
  - `/qa-logs` trả 20 câu mỗi trang kèm `total`: phải có phân trang; đổi bộ lọc thì về trang 1.
  - Câu trả lời dùng lại `AnswerText` và `CitationPanel`. `course_id` có thể là `null` (hỏi trên mọi học phần, hoặc học phần đã xoá).
  - Khi đang nhập ghi chú hoặc câu trả lời đúng thì không để dữ liệu tải lại ghi đè lên form.
  - Chỉ giảng viên và admin vào được hai trang này; học viên không thấy mục trong menu.
- **Ghi chú bàn giao:**
  - Đã thêm duy nhất thư viện `recharts` (`package.json`, `package-lock.json`); dựng `ReviewPage.jsx` + `QaFlagForm.jsx` (lọc học phần/đánh dấu, đổi lọc về trang 1, phân trang 20 câu/trang, tái sử dụng `AnswerText` + `CitationPanel` kèm `panelRef` cuộn tới nguồn trên mobile, xử lý `course_id = null` và `latency_ms`, giữ nguyên bản nháp form khi danh sách tải lại, `alert-sticky`, `readOnly` khi đang lưu, `latestFetch` chống đè phản hồi cũ) và `StatsPage.jsx` (KPI + 3 biểu đồ Recharts đọc màu từ biến `:root` CSS, không viết cứng mã màu trong JSX, `min-width: 0` chống tràn ở 375px).
  - Đã thay Placeholder AG-06 trong `App.jsx` (giữ `ProtectedRoute roles={["lecturer", "admin"]}`), không sửa `api.js` (`USE_MOCK = true`) hay `mocks/**`.
  - Kiểm tra: `npm.cmd run build` xanh (763ms), `npm.cmd audit` báo **0 lỗ hổng**, quét JSX không có mã màu cứng hay `dangerouslySetInnerHTML`, kiểm thử Node ESM cho `hv01` (chặn 403 toàn bộ 5 API), `gv01` và `admin` đều đạt; lưu ý chưa chụp kiểm tra trực quan 375px trên trình duyệt thật (CSS đã có `@media (max-width: 768px)` 1 cột, `min-width: 0` và `max-width: 100%`). Nhánh `ag/AG-06`, chưa merge vào `main`.
- **Kết quả review** (Claude Code, 2026-12-24, chạy trên trình duyệt với mock và API thật, cỡ 1200px và 375px): đạt, đã gộp. Trang Thống kê mới thử được với mock vì backend `/stats/*` chưa viết. Claude Code sửa 5 lỗi, Antigravity lưu ý cho các việc sau:
  1. Bấm "Làm mới" thì danh sách bị thay bằng dòng "Đang tải...", form bị gỡ và mất bản nháp: giữ danh sách cũ trong lúc tải lại.
  2. Đánh dấu câu cuối cùng của trang cuối khi đang lọc thì kẹt ở trang trống, không có nút quay lại: tự lùi về trang còn dữ liệu.
  3. `recharts` làm gói JS chính tăng lên 207 kB (gzip), học viên cũng phải tải: nạp trang Thống kê bằng `lazy()`, gói chính còn 76 kB.
  4. Bộ lọc học phần chỉ áp dụng cho biểu đồ chủ đề nhưng đặt ở đầu trang, và đổi lọc làm trắng cả trang: chuyển vào thẻ chủ đề, giữ số liệu cũ khi tải.
  5. Nhãn biểu đồ chủ đề dính nhau ở 375px: đổi sang cột ngang.

### AG-07 · Xem nội dung trang và trạng thái xử lý — `done` (sau AG-02)
- **Được sửa:** `frontend/src/pages/Library*.jsx`, `frontend/src/pages/Reader*.jsx`, `frontend/src/components/**`, `frontend/src/mocks/**`, `frontend/src/styles.css`, `frontend/src/App.jsx` (chỉ thêm route đọc trang), `frontend/src/api.js` (chỉ thêm `versionStatus`, `getPage`, `reprocess` theo contract v0.4)
- **Làm:**
  - Trang đọc `/read/:versionId/:pageNo`: hiện văn bản một trang, nút trang trước/sau, ô nhảy tới trang, nhãn "Nhận dạng từ ảnh (OCR)" khi `from_ocr`. Giữ nguyên xuống dòng, không render HTML từ nội dung.
  - Trang chi tiết: khi `pending` hoặc `processing` thì hỏi lại trạng thái mỗi 3 giây và dừng khi xong hoặc rời trang; khi `failed` hiện `error` và nút "Xử lý lại" (chỉ người quản lý).
  - Nút "Đọc" cho mọi người có quyền xem khi phiên bản `ready`.
  - Bấm vào một kết quả ở trang Tìm kiếm thì mở `/read/:versionId/:pageNo` tương ứng (được sửa thêm `frontend/src/pages/SearchPage.jsx`).
  - Khung trích dẫn (`CitationPanel`) có thêm nút "Mở trang" tới `/read/:versionId/:pageNo` của nguồn đang chọn.
  - API trạng thái chỉ cho người tải lên và admin: không gọi cho người khác. Trang không tồn tại hoặc chưa xử lý xong trả 404: hiện thông báo và nút quay lại tài liệu.
  - Chuyển trang nhanh nhiều lần thì chỉ hiện trang bấm sau cùng (xem lưu ý review AG-03, AG-06).
- **Kiểm tra:** `npm.cmd run build`; thao tác được với mock ở đủ bốn trạng thái.
- **Ghi chú bàn giao:**
  - Đã thêm `mocks/pages.js` (khớp mọi trang `MOCK_SEARCH_HITS`/`MOCK_ANSWERS`, có trang OCR `101:2`, `106:1`, trang chứa `<stdio.h>` thuần `101:1`, đủ 4 trạng thái `pending`/`processing`/`ready`/`failed`) và bổ sung `versionStatus`, `getPage`, `reprocess` trong `api.js` (giữ `USE_MOCK = true`, mô phỏng chuyển `pending → processing → ready` khi poll).
  - Đã dựng `ReaderPage.jsx` (`/read/:versionId/:pageNo`: văn bản thuần giữ xuống dòng, không HTML, nhãn OCR, trước/sau/nhảy trang kèm `isComposing`, `latestFetch` chống đè khi chuyển trang nhanh, giữ nội dung cũ khi đang chuyển trang cùng phiên bản, xử lý 404 và lỗi khác tách biệt); cập nhật `LibraryDetailPage.jsx` (chỉ gọi `versionStatus`/`reprocess` khi `can_manage = true`, poll mỗi 3 giây và dừng khi xong/rời trang/401/403 mà không làm trắng trang hay mất form đang nhập, hiện `error` + nút "Xử lý lại" khi `failed`, nút "Đọc" cho mọi người có quyền xem khi `ready`), `SearchPage.jsx` (bấm kết quả mở `/read/:versionId/:pageNo`), `CitationPanel.jsx` (nút "Mở trang") và `App.jsx` (thêm route đọc).
  - Kiểm tra: `npm.cmd ci` (0 lỗ hổng), `npm.cmd run build` xanh (495ms, gói chính 82.88 kB gzip, `StatsPage` vẫn lazy), không có mã màu cứng hay `dangerouslySetInnerHTML`, kiểm thử Node ESM đủ 4 trạng thái + quyền `403`/`404`/`409` + mọi trang đích từ Tìm kiếm đều xanh; nhánh `ag/AG-07`, chưa merge, chưa push.
- **Kết quả review** (Claude Code, 2026-12-24, chạy trên trình duyệt với mock và API thật): đạt. Claude Code sửa 3 lỗi, Antigravity lưu ý cho các việc sau:
  1. Nút "Mở trang" trong khung trích dẫn rời khỏi trang Hỏi trợ lý nên mất cả hội thoại: mở ở thẻ mới.
  2. Bấm "Trang sau" ngay khi vừa mở thì tên tài liệu biến mất hẳn, vì phản hồi lấy tên bị coi là cũ: tách việc lấy tên khỏi việc tải trang.
  3. Trang trắng hiện khung rỗng: thêm dòng giải thích.
