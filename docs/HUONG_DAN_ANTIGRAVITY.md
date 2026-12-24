# Hướng dẫn kết nối và giao việc cho Antigravity

Claude Code và Antigravity không nói chuyện trực tiếp với nhau. Hai bên làm việc trên **cùng một repo Git**:
- Claude Code viết việc vào `docs/TASKS.md`.
- Antigravity đọc task, làm trên nhánh riêng `ag/AG-xx`, xong thì đổi trạng thái sang `review`.
- Claude Code review rồi nhóm trưởng merge.

Bạn là người chuyển lời giữa hai bên bằng các câu lệnh mẫu bên dưới.

> Tên menu của Antigravity có thể khác nhau tuỳ phiên bản. Nếu không thấy đúng chữ như dưới đây, hãy tìm mục có ý nghĩa tương tự.

## 1. Kết nối (làm một lần)

1. **Mở dự án:** trong Antigravity chọn **File → Open Folder** rồi chọn **`D:\Tri_thuc_noi_ag`**.
   - Đây là git worktree riêng của Antigravity: cùng một repo, nhưng thư mục làm việc khác.
   - Claude Code dùng `D:\Tri_thuc_noi` (nhánh `main`).
   - Nhờ vậy, hai bên chuyển nhánh không ảnh hưởng nhau.
   - **Không mở `D:\Tri_thuc_noi` trong Antigravity.**
2. **Kiểm tra quy tắc:** repo đã có sẵn `.agent/rules/project.md`. Đây là rule của workspace, luôn bật, yêu cầu Antigravity đọc `AGENTS.md`.
   - Mở phần **Customizations / Rules** của Antigravity và kiểm tra có rule `project` ở mục Workspace.
   - Nếu không thấy, tạo một Workspace rule mới, chế độ *Always On*, rồi dán toàn bộ nội dung `AGENTS.md` vào.
3. **Chế độ làm việc:** khi giao task, chọn chế độ **Planning** (có kế hoạch, cho bạn duyệt trước). Không dùng chế độ tự chạy hoàn toàn.
   - Nếu có tuỳ chọn duyệt lệnh terminal, để ở mức **hỏi trước khi chạy**.
4. **Kiểm tra Git:** mở terminal trong Antigravity và chạy `git worktree list`. Kết quả phải có hai dòng: `D:/Tri_thuc_noi [main]` và `D:/Tri_thuc_noi_ag [ag/...]`.

**Lưu ý:** commit do Antigravity tạo mang tên Git của repo (`Group_3_B5D15`).
- Antigravity chỉ làm phần giao diện và dữ liệu giả. Phần cốt lõi do nhóm trưởng và Claude Code viết.
- Ghi việc dùng Antigravity và Claude vào `docs/AI_USAGE.md`.

## 2. Câu lệnh mẫu

### Lệnh 0 — Làm quen (dán một lần ở cuộc trò chuyện đầu tiên)
```
Đọc AGENTS.md, CLAUDE.md, docs/TASKS.md và docs/API_CONTRACT.md trong repo này.
Tóm tắt lại cho tôi: (1) bạn được phép và không được phép sửa những gì,
(2) quy trình nhận và bàn giao một task AG-xx. Chưa sửa tệp nào.
```

### Lệnh giao task (đổi `AG-01` thành mã task cần làm)
```
Làm task AG-01 trong docs/TASKS.md, tuân thủ AGENTS.md.
- Làm trong D:\Tri_thuc_noi_ag. Tạo nhánh: git switch -c ag/AG-01 main
  (đã có thì git switch ag/AG-01), đổi trạng thái task sang doing.
- Lập kế hoạch cho tôi duyệt trước khi sửa code.
- Chỉ sửa các tệp trong mục "Được sửa" của task.
- Xong thì chạy phần "Kiểm tra" của task, commit "AG-01: <mô tả>",
  đổi trạng thái sang review và viết Ghi chú bàn giao. Không merge vào main.
```

### Lệnh sửa theo review (khi Claude Code yêu cầu sửa)
```
Trên nhánh ag/AG-01, đọc mục "Yêu cầu sửa" dưới task AG-01 trong docs/TASKS.md
và sửa theo đó. Chạy lại phần Kiểm tra, commit "AG-01: sửa theo review",
giữ trạng thái review.
```

## 3. Vòng phối hợp hằng ngày

| Bước | Ai | Làm gì |
|---|---|---|
| 1 | Bạn → Claude Code | "Giao việc tiếp theo cho Antigravity" (Claude cập nhật `TASKS.md`, commit lên `main`) |
| 2 | Bạn → Antigravity | Dán **Lệnh giao task** |
| 3 | Antigravity | Làm trên `ag/AG-xx`, xong thì chuyển sang `review` |
| 4 | Bạn → Claude Code | "Review nhánh ag/AG-xx" (Claude xem diff, chạy build/test, ghi Yêu cầu sửa hoặc đề xuất merge) |
| 5 | Bạn | Đồng ý merge, hoặc dán **Lệnh sửa theo review** cho Antigravity |

**Làm song song:** có thể giao cùng lúc các task không đụng cùng tệp, ví dụ AG-05 (backend seed) cùng với AG-01 (frontend). Không giao song song AG-02, AG-03, AG-04, AG-06 trước khi AG-01 đã được merge.

**Tránh xung đột:** trong lúc Antigravity đang làm, đừng để Claude Code sửa các tệp trong mục "Được sửa" của task đó.
