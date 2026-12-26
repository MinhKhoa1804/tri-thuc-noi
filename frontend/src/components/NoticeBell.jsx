// Chuông thông báo trên thanh đầu trang: số tin chưa đọc, đổi màu khi còn việc khẩn chưa xong.
import { useEffect, useState } from "react";
import { NavLink } from "react-router-dom";
import * as api from "../api.js";

export const NOTICE_POLL_MS = 30000;
const CHANGED = "ttn-notices-changed";

/** Gọi sau khi người dùng đọc hoặc hoàn thành một thông báo, để chuông cập nhật ngay. */
export const refreshBell = () => window.dispatchEvent(new Event(CHANGED));

export default function NoticeBell({ onOpen }) {
  const [{ unread, urgent }, setCounts] = useState({ unread: 0, urgent: 0 });

  useEffect(() => {
    let active = true;
    const load = () =>
      api
        .countNotices()
        .then((counts) => active && setCounts(counts))
        .catch(() => {}); // mất mạng tạm thời thì giữ số cũ, lần sau hỏi lại
    load();
    const timer = setInterval(load, NOTICE_POLL_MS);
    window.addEventListener(CHANGED, load);
    window.addEventListener("focus", load);
    return () => {
      active = false;
      clearInterval(timer);
      window.removeEventListener(CHANGED, load);
      window.removeEventListener("focus", load);
    };
  }, []);

  const parts = [unread > 0 && `${unread} chưa đọc`, urgent > 0 && `${urgent} việc khẩn chưa xong`].filter(Boolean);
  const label = `Thông báo${parts.length > 0 ? `: ${parts.join(", ")}` : ""}`;

  return (
    <NavLink to="/notices" className="notice-bell" aria-label={label} title={label} onClick={onOpen}>
      <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9" />
        <path d="M10.3 21a2 2 0 0 0 3.4 0" />
      </svg>
      {(unread > 0 || urgent > 0) && (
        <span className={`notice-bell-count ${urgent > 0 ? "urgent" : ""}`} aria-hidden="true">
          {unread > 99 ? "99+" : unread || "!"}
        </span>
      )}
    </NavLink>
  );
}
