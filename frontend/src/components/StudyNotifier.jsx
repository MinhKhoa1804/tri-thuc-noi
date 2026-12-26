// Báo cho người tạo biết bộ ôn tập đã sinh xong, dù đang ở trang nào.
// Danh sách bộ đang chờ nằm trong trình duyệt, nên tải lại trang hay mở lại sau vẫn được báo.
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import * as api from "../api.js";

const POLL_MS = 4000;
const CHANGED = "ttn-study-watch";
const keyOf = (userId) => `ttn_study_watch_${userId}`;

function readWatched(userId) {
  try {
    const list = JSON.parse(localStorage.getItem(keyOf(userId)));
    return Array.isArray(list) ? list : [];
  } catch {
    return [];
  }
}

function saveWatched(userId, list) {
  try {
    if (list.length > 0) localStorage.setItem(keyOf(userId), JSON.stringify(list));
    else localStorage.removeItem(keyOf(userId));
  } catch {
    // trình duyệt chặn bộ nhớ: không báo được, danh sách ở trang Ôn tập vẫn tự cập nhật
  }
}

/** Gọi ngay sau khi tạo một bộ ôn tập. */
export function watchStudySet(userId, { id, created_at }) {
  saveWatched(userId, [...readWatched(userId), { id, created_at }]);
  window.dispatchEvent(new Event(CHANGED));
}

export default function StudyNotifier({ userId }) {
  const [waiting, setWaiting] = useState(() => readWatched(userId).length > 0);
  const [notices, setNotices] = useState([]); // các bộ vừa sinh xong hoặc bị lỗi

  useEffect(() => {
    const sync = () => setWaiting(readWatched(userId).length > 0);
    window.addEventListener(CHANGED, sync);
    window.addEventListener("storage", sync); // tạo ở thẻ khác của cùng trình duyệt
    return () => {
      window.removeEventListener(CHANGED, sync);
      window.removeEventListener("storage", sync);
    };
  }, [userId]);

  const check = useCallback(async () => {
    const asked = new Set(readWatched(userId).map((item) => item.id));
    let sets;
    try {
      sets = await api.listStudySets();
    } catch {
      return; // mất mạng tạm thời thì lần sau hỏi lại
    }
    // Đọc lại sau khi chờ: trong lúc đó người dùng có thể vừa tạo thêm bộ khác
    const watched = readWatched(userId);
    const done = [];
    const left = watched.filter((item) => {
      if (!asked.has(item.id)) return true; // tạo sau khi đã gửi yêu cầu, chưa thể có trong `sets`
      // So cả giờ tạo, vì mã của bộ đã xoá có thể được cấp lại cho bộ khác
      const set = sets.find((candidate) => candidate.id === item.id && candidate.created_at === item.created_at);
      if (set && set.status !== "pending") done.push(set);
      return set ? set.status === "pending" : false;
    });
    if (left.length !== watched.length) saveWatched(userId, left);
    setWaiting(left.length > 0);
    if (done.length > 0) setNotices((prev) => [...prev, ...done]);
  }, [userId]);

  useEffect(() => {
    if (!waiting) return undefined;
    check();
    const timer = setInterval(check, POLL_MS);
    return () => clearInterval(timer);
  }, [waiting, check]);

  // Đang mở thẻ khác của trình duyệt thì vẫn thấy dấu hiệu trên tên thẻ
  useEffect(() => {
    if (notices.length === 0) return undefined;
    const title = document.title;
    document.title = `(${notices.length}) Ôn tập đã xong · ${title}`;
    return () => {
      document.title = title;
    };
  }, [notices.length]);

  const dismiss = (set) => setNotices((prev) => prev.filter((item) => item !== set));

  return (
    <div className="toast-stack" role="status">
      {notices.map((set) => (
        <div key={`${set.id}-${set.created_at}`} className={`toast ${set.status === "failed" ? "toast-error" : ""}`}>
          <strong>{set.status === "failed" ? "Không tạo được bộ ôn tập" : "Đã tạo xong bộ ôn tập"}</strong>
          <span>
            {set.title}
            {set.status === "failed" ? `: ${set.error || "hãy thử lại"}` : `, gồm ${set.card_count} thẻ. Xem lại rồi công bố cho học viên.`}
          </span>
          <div className="toast-actions">
            <Link to={`/study/${set.id}`} className="btn btn-primary btn-sm" onClick={() => dismiss(set)}>
              Xem ngay
            </Link>
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => dismiss(set)}>
              Đóng
            </button>
          </div>
        </div>
      ))}
    </div>
  );
}
