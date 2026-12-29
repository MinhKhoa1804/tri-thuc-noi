# Nhận diện thương hiệu — Tri Thức Nội

- **Tên sản phẩm:** Tri Thức Nội
- **Khẩu hiệu (gợi ý):** Thư viện học liệu số & trợ lý học tập
- **Logo:** `logo.webp`. Hình ảnh: cuốn sách mở trong bong bóng hội thoại, mạch điện tử và ngôi sao AI, tức là học liệu kết hợp hỏi đáp.

## Logo Học viện
- `hoc-vien.svg` (bản dùng trong giao diện: `frontend/public/hoc-vien.svg`): logo Học viện Kỹ thuật và Công nghệ An ninh, vẽ lại bằng nét vector theo ảnh gốc 960×960 nên phóng to không bị nhoè. Màu xanh `#0C82BA`, đỏ `#EC3238`. Chữ đã chuyển thành nét, máy không cần cài phông.
- Đặt cạnh logo Tri Thức Nội, không thay thế: thanh điều hướng 38px, trang đăng nhập 120px.
- Nền trắng hình tròn nằm sẵn trong logo nên dùng được ở cả chế độ sáng và tối. Không đổi màu, không kéo méo, không cắt.

## Bảng màu (ước lượng từ logo)
| Tên biến CSS | Mã màu | Dùng cho |
|---|---|---|
| `--brand-navy` | `#0F1C3A` | Thanh điều hướng, tiêu đề, chữ đậm |
| `--brand-blue` | `#2B63E6` | Nút chính, liên kết, trạng thái đang chọn |
| `--brand-cyan` | `#17B3CF` | Điểm nhấn, số nguồn trích dẫn `[1]`, `<mark>` tô từ khoá (nền cyan nhạt) |
| `--brand-white` | `#FFFFFF` | Nền nội dung |
| `--brand-bg` | `#F4F7FC` | Nền trang |

## Cách dùng trong frontend
- Chép `docs/brand/logo.webp` sang `frontend/public/logo.webp`.
- Trong `index.html`: `<link rel="icon" href="/logo.webp" />`, `<title>Tri Thức Nội</title>`.
- Thanh điều hướng: logo cao 32–36px cùng chữ "Tri Thức Nội" màu trắng, trên nền `--brand-navy`.
- Trang đăng nhập: logo lớn khoảng 120px ở giữa, dưới là tên và khẩu hiệu.
- Khai báo bảng màu thành biến CSS trong `:root` của `styles.css`; không viết cứng mã màu trong component.
- Chế độ tối (`[data-theme="dark"]` trong `styles.css`) chỉ đổi các biến ngữ nghĩa. Vì vậy chữ và nền trong trang dùng `--text`, `--link`, `--surface`, `--bg`; `--brand-*` chỉ dùng cho chỗ giữ nguyên màu ở cả hai chế độ (thanh điều hướng, nút chính).
