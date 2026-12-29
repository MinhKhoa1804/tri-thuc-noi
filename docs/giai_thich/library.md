# Giải thích mô-đun quản lý học liệu (`library`)

Người trình bày: Nguyễn Lê Minh Khoa. Mã nguồn: `backend/app/modules/library/`.

## 1. Chia tệp theo nhiệm vụ
| Tệp | Nhiệm vụ |
|---|---|
| `router.py` | Nhận yêu cầu, trả kết quả; không chứa quy tắc |
| `service.py` | Quy tắc nghiệp vụ: tạo, sửa, xoá, phiên bản, cấp quyền |
| `permissions.py` | Ai được xem, tải, quản lý tài liệu nào |
| `storage.py` | Kiểm tra và lưu tệp trên đĩa |
| `schemas.py` | Hình dạng dữ liệu vào và ra |
| `models.py` | Các bảng CSDL |

## 2. Tải một tài liệu lên
1. Kiểm tra vai trò giảng viên, học phần có thật, chương thuộc đúng học phần.
2. Đọc tệp từng khối 1 MB: vừa ghi đĩa, vừa cộng dung lượng, vừa tính SHA-256.
3. Xem nội dung thật: PDF phải có `%PDF-`; DOCX và PPTX là tệp ZIP, bên trong phải có `word/document.xml` hoặc `ppt/presentation.xml`.
4. Ghi `documents` và `document_versions` (trạng thái `pending`) trong một giao dịch.
5. Nếu ghi CSDL lỗi thì xoá tệp vừa lưu, không để lại tệp rác.

## 3. Phân quyền
| Vai trò | Xem, tải | Quản lý |
|---|---|---|
| Quản trị viên tối cao, đồng quản trị viên | Tất cả | Tất cả |
| Giảng viên | Tài liệu mình tạo, cộng tài liệu được cấp quyền | Tài liệu mình tạo |
| Học viên | Tài liệu được cấp quyền theo vai trò hoặc theo lớp | Không |

Tài liệu mới mặc định **riêng tư**: quên cấp quyền thì học viên chưa thấy, an toàn hơn là lộ nhầm.

Điều kiện quyền nằm ngay trong câu SQL (`EXISTS` trên bảng `document_access`), nên tài liệu không được phép không bao giờ được đọc ra khỏi CSDL.

## 4. Phiên bản
- Mỗi lần cập nhật tạo phiên bản mới, bản cũ vẫn tải lại được.
- Tệp giống hệt bản hiện tại (so bằng SHA-256) bị từ chối.
- `allowed_version_ids` trả về bản mới nhất **đã xử lý xong**. Khi bản mới đang OCR, tìm kiếm và trợ lý vẫn dùng bản cũ, tài liệu không biến mất.

## 5. Độ phức tạp
| Thao tác | Độ phức tạp |
|---|---|
| Lưu tệp | O(dung lượng) thời gian; bộ nhớ khoảng 1 MB cho mỗi lần đọc |
| Lọc theo tên | O(D·L), với D là số tài liệu được xem, L là độ dài tên |
| Kiểm tra quyền | Một truy vấn CSDL cho mỗi yêu cầu, không lặp theo từng tài liệu |

## 6. Câu hỏi vấn đáp có thể gặp
1. **Vì sao không tin phần mở rộng của tệp?** Vì ai cũng đổi được `virus.exe` thành `bai.pdf`. Phải xem nội dung.
2. **Vì sao đặt tên tệp ngẫu nhiên?** Tên kiểu `../../app.db` có thể ghi đè tệp hệ thống (path traversal), và hai tệp trùng tên sẽ đè nhau.
3. **Vì sao không có quyền xem lại trả 404 chứ không phải 403?** Trả 403 là gián tiếp thừa nhận tài liệu có tồn tại. Trả 403 chỉ khi người dùng xem được nhưng không được tải hoặc sửa.
4. **Hai người cùng tải bản mới một lúc thì sao?** Ràng buộc duy nhất `(document_id, version_no)` trong CSDL chặn người sau, hệ thống trả 409 và xoá tệp thừa.
5. **Vì sao lưu tệp trên đĩa mà không lưu trong CSDL?** CSDL sẽ phình to và sao lưu chậm. CSDL chỉ giữ đường dẫn và mã băm.
6. **Xoá tài liệu thì thống kê có sai không?** Nhật ký truy cập được giữ lại, chỉ bỏ liên kết tới tài liệu.
7. **Hạn chế?** Kiểm tra định dạng không thay được quét virus; lọc theo tên xử lý trong Python, đủ cho vài nghìn tài liệu.
8. **Cảnh báo tệp trùng thế nào?** Trình duyệt tính mã SHA-256 của tệp vừa chọn rồi hỏi máy chủ mã đó đã có chưa, nên biết trước khi tải lên. Máy chủ chỉ nêu tài liệu người hỏi được xem. Khác một byte là khác mã, nên cùng nội dung mà lưu lại lần nữa thì không nhận ra. Trình duyệt chỉ cho tính mã khi trang mở bằng https hoặc `localhost`.
