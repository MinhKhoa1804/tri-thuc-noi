// Nhãn, huy hiệu và tiện ích hiển thị siêu dữ liệu tài liệu theo hợp đồng API v0.2.

export const DOCUMENT_KIND_OPTIONS = [
  { value: "giao_trinh", label: "Giáo trình" },
  { value: "bai_giang", label: "Bài giảng" },
  { value: "slide", label: "Slide" },
  { value: "de_cuong", label: "Đề cương" },
];

export const DOCUMENT_KIND_LABELS = Object.fromEntries(
  DOCUMENT_KIND_OPTIONS.map((item) => [item.value, item.label])
);

export const VERSION_STATUS_OPTIONS = [
  { value: "pending", label: "Chờ xử lý" },
  { value: "processing", label: "Đang xử lý" },
  { value: "ready", label: "Sẵn sàng" },
  { value: "failed", label: "Lỗi xử lý" },
];

export const VERSION_STATUS_LABELS = Object.fromEntries(
  VERSION_STATUS_OPTIONS.map((item) => [item.value, item.label])
);

export function DocumentKindBadge({ kind }) {
  return (
    <span className="badge">{DOCUMENT_KIND_LABELS[kind] || kind}</span>
  );
}

export function DocumentStatusBadge({ status }) {
  const safeStatus = VERSION_STATUS_LABELS[status] ? status : "pending";
  return (
    <span className={`badge status-badge status-${safeStatus}`}>
      {VERSION_STATUS_LABELS[safeStatus]}
    </span>
  );
}

/** Chuyển chuỗi thời gian ISO 8601 (UTC) sang giờ địa phương của máy người dùng. */
export function formatLocalDateTime(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;
  return date.toLocaleString("vi-VN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}
