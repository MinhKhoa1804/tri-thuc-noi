// Phần hiện chung của một thông báo: nhãn "Khẩn", hạn hoàn thành, người gửi.
const SOON_MS = 24 * 3600 * 1000;

export const formatTime = (iso) =>
  new Date(iso).toLocaleString("vi-VN", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit", year: "numeric" });

export function UrgentBadge({ done = false }) {
  return <span className={`badge badge-urgent ${done ? "done" : ""}`}>Khẩn</span>;
}

export default function NoticeMeta({ notice, children }) {
  const left = new Date(notice.due_at) - Date.now();
  const open = !notice.done_at;
  const late = open && left < 0;
  return (
    <p className="notice-meta muted">
      <span className={open && left < SOON_MS ? "notice-due-soon" : ""}>
        {late ? "Quá hạn" : "Hạn"}: {formatTime(notice.due_at)}
      </span>
      {children}
    </p>
  );
}
