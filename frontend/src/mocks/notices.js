// Dữ liệu giả cho trang Thông báo. Hạn tính từ lúc mở trang để lúc nào xem cũng hợp lý.
const hours = (n) => new Date(Date.now() + n * 3600 * 1000).toISOString();

const notice = (id, fields) => ({
  id,
  urgent: false,
  file_name: null,
  sender: "Giảng viên Nguyễn A",
  read_at: null,
  received_at: null,
  done_at: null,
  ...fields,
});

/** Thông báo mỗi tài khoản giả nhận được. */
export const MOCK_NOTICES = [
  notice(1, {
    title: "Nộp lại danh sách nhóm",
    body: "Mỗi nhóm nộp danh sách có đủ họ tên và mã học viên.\nBản trước thiếu mã của nhiều bạn.",
    due_at: hours(5),
    created_at: hours(-3),
    urgent: true,
  }),
  notice(2, {
    title: "Đọc trước chương Ngăn xếp",
    body: "Đọc chương Ngăn xếp trong Thư viện và làm bộ ôn tập đi kèm.",
    due_at: hours(96),
    created_at: hours(-1),
  }),
];

/** Thông báo giảng viên và quản trị viên giả đã gửi, kèm tình trạng người nhận. */
export const MOCK_SENT_NOTICE = {
  ...notice(1, MOCK_NOTICES[0]),
  audience: "KTLT-01",
  recipients: 1,
  read: 0,
  received: 0,
  done: 0,
};
