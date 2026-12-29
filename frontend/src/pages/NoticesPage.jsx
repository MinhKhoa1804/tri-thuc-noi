// Trang Thông báo. Người nhận: việc khẩn chưa xong nằm trên cùng (máy chủ sắp xếp). Người gửi: soạn và theo dõi ai chưa xong.
import { useCallback, useEffect, useRef, useState } from "react";
import { hasRole, useAuth } from "../AuthContext.jsx";
import * as api from "../api.js";
import { NOTICE_POLL_MS, refreshBell } from "../components/NoticeBell.jsx";
import LoadError from "../components/LoadError.jsx";
import NoticeForm from "../components/NoticeForm.jsx";
import NoticeMeta, { UrgentBadge, formatTime } from "../components/NoticeMeta.jsx";

const PAGE_SIZE = 50; // theo máy chủ

/** Danh sách có phân trang, tự tải lại định kỳ. Bỏ qua câu trả lời đến muộn của lần gọi cũ. */
function usePagedList(fetchPage) {
  const [page, setPage] = useState(1);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const latest = useRef(0);

  const load = useCallback(async () => {
    const call = ++latest.current;
    try {
      const result = await fetchPage(page);
      if (call !== latest.current) return;
      setData(result);
      setError("");
    } catch (err) {
      if (call === latest.current) setError(err.message || "Không tải được thông báo.");
    }
  }, [fetchPage, page]);

  useEffect(() => {
    load();
    const timer = setInterval(load, NOTICE_POLL_MS);
    return () => {
      latest.current += 1; // rời trang thì không nhận kết quả nữa
      clearInterval(timer);
    };
  }, [load]);

  return { data, error, setError, load, page, setPage };
}

function ListState({ list, empty }) {
  const pages = Math.ceil((list.data?.total || 0) / PAGE_SIZE);
  return (
    <>
      {list.error && (
        <LoadError message={list.error} onRetry={list.load} />
      )}
      {!list.data && !list.error && <p className="muted">Đang tải...</p>}
      {list.data?.total === 0 && empty}
      {pages > 1 && (
        <div className="pagination">
          <button type="button" className="btn btn-secondary btn-sm" disabled={list.page <= 1} onClick={() => list.setPage(list.page - 1)}>
            Trang trước
          </button>
          <span className="muted">
            Trang {list.page}/{pages}
          </span>
          <button type="button" className="btn btn-secondary btn-sm" disabled={list.page >= pages} onClick={() => list.setPage(list.page + 1)}>
            Trang sau
          </button>
        </div>
      )}
    </>
  );
}

function FileButton({ notice }) {
  const [error, setError] = useState("");
  if (!notice.file_name) return null;
  return (
    <div>
      <button
        type="button"
        className="btn btn-secondary btn-sm"
        onClick={() => {
          setError("");
          api.downloadNoticeFile(notice).catch((err) => setError(err.message));
        }}
      >
        Tải tệp: {notice.file_name}
      </button>
      {error && <p className="alert alert-error">{error}</p>}
    </div>
  );
}

function Inbox() {
  const list = usePagedList(api.listNotices);
  const [openId, setOpenId] = useState(null);
  const [busy, setBusy] = useState(false);

  async function mark(notice, step) {
    setBusy(true);
    try {
      await api.markNotice(notice.id, step);
      await list.load();
      refreshBell();
    } catch (err) {
      list.setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function toggleOpen(notice) {
    const opening = openId !== notice.id;
    setOpenId(opening ? notice.id : null);
    if (opening && !notice.read_at) mark(notice, "read");
  }

  return (
    <>
      <ul className="notice-list">
        {list.data?.items.map((notice) => {
          const open = openId === notice.id;
          const pendingUrgent = notice.urgent && !notice.done_at;
          return (
            <li key={notice.id} className={`card notice-item ${pendingUrgent ? "urgent" : ""}`}>
              <button type="button" className="notice-head" aria-expanded={open} onClick={() => toggleOpen(notice)}>
                <span className="notice-title-row">
                  {notice.urgent && <UrgentBadge done={Boolean(notice.done_at)} />}
                  <span className={notice.read_at ? "" : "notice-unread"}>{notice.title}</span>
                  {!notice.read_at && <span className="badge">Mới</span>}
                  {notice.done_at ? (
                    <span className="badge badge-accent">Đã hoàn thành</span>
                  ) : (
                    notice.received_at && <span className="badge badge-neutral">Đã nhận</span>
                  )}
                </span>
                <span aria-hidden="true">{open ? "▴" : "▾"}</span>
              </button>
              <NoticeMeta notice={notice}>
                <span>Từ {notice.sender}</span>
                <span>Gửi lúc {formatTime(notice.created_at)}</span>
              </NoticeMeta>
              {open && (
                <div className="notice-body">
                  <p className="preserve-lines">{notice.body}</p>
                  <FileButton notice={notice} />
                  {!notice.done_at && (
                    <div className="form-actions">
                      {!notice.received_at && (
                        <button type="button" className="btn btn-secondary" disabled={busy} onClick={() => mark(notice, "received")}>
                          Đã nhận
                        </button>
                      )}
                      <button type="button" className="btn btn-primary" disabled={busy} onClick={() => mark(notice, "done")}>
                        Đã hoàn thành
                      </button>
                    </div>
                  )}
                </div>
              )}
            </li>
          );
        })}
      </ul>
      <ListState
        list={list}
        empty={
          <section className="card state-card">
            <h2>Chưa có thông báo nào</h2>
            <p className="muted">Khi giảng viên hoặc quản trị viên gửi thông báo, nó sẽ hiện ở đây.</p>
          </section>
        }
      />
    </>
  );
}

const STATE = (row) =>
  row.done_at ? "Đã hoàn thành" : row.received_at ? "Đã nhận, chưa xong" : row.read_at ? "Đã đọc, chưa nhận" : "Chưa đọc";

function Recipients({ notice }) {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");

  const latest = useRef(0);

  const load = useCallback(async () => {
    const call = ++latest.current;
    try {
      const data = await api.listNoticeRecipients(notice.id);
      if (call !== latest.current) return;
      setRows(data);
      setError("");
    } catch (err) {
      if (call === latest.current) setError(err.message);
    }
  }, [notice.id]);

  // Số liệu đổi (người nhận vừa bấm) thì tải lại bảng cho khớp
  useEffect(() => {
    load();
  }, [load, notice.read, notice.received, notice.done]);

  if (error) return <LoadError message={error} onRetry={load} />;
  if (!rows) return <p className="muted">Đang tải...</p>;
  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            <th>Người nhận</th>
            <th>Tình trạng</th>
            <th>Lúc</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => {
            const at = row.done_at || row.received_at || row.read_at;
            return (
              <tr key={row.username}>
                <td>
                  {row.full_name} <span className="muted">({row.username})</span>
                </td>
                <td>{STATE(row)}</td>
                <td>{at ? formatTime(at) : "—"}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function Sent() {
  const list = usePagedList(api.listSentNotices);
  const [openId, setOpenId] = useState(null);

  return (
    <>
      <ul className="notice-list">
        {list.data?.items.map((notice) => {
          const open = openId === notice.id;
          const finished = notice.recipients > 0 && notice.done === notice.recipients;
          return (
            <li key={notice.id} className="card notice-item">
              <button type="button" className="notice-head" aria-expanded={open} onClick={() => setOpenId(open ? null : notice.id)}>
                <span className="notice-title-row">
                  {notice.urgent && <UrgentBadge done={finished} />}
                  <span>{notice.title}</span>
                  <span className={`badge ${finished ? "badge-accent" : "badge-neutral"}`}>
                    {notice.done}/{notice.recipients} đã xong
                  </span>
                </span>
                <span aria-hidden="true">{open ? "▴" : "▾"}</span>
              </button>
              <NoticeMeta notice={{ due_at: notice.due_at, done_at: finished }}>
                <span>Gửi tới {notice.audience}</span>
                <span>
                  {notice.read}/{notice.recipients} đã đọc · {notice.received}/{notice.recipients} đã nhận
                </span>
              </NoticeMeta>
              {open && (
                <div className="notice-body">
                  <p className="preserve-lines">{notice.body}</p>
                  <FileButton notice={notice} />
                  <Recipients notice={notice} />
                </div>
              )}
            </li>
          );
        })}
      </ul>
      <ListState
        list={list}
        empty={
          <section className="card state-card">
            <h2>Bạn chưa gửi thông báo nào</h2>
            <p className="muted">Bấm “Soạn thông báo” để giao việc cho lớp hoặc từng người.</p>
          </section>
        }
      />
    </>
  );
}

const TABS = [
  ["inbox", "Nhận được"],
  ["sent", "Đã gửi"],
];

export default function NoticesPage() {
  const { user } = useAuth();
  const isStaff = hasRole(user, ["lecturer", "admin"]);
  const [tab, setTab] = useState("inbox");
  const [writing, setWriting] = useState(false);
  const [message, setMessage] = useState("");

  return (
    <div className="study-page">
      <div className="page-header">
        <div>
          <h1>Thông báo</h1>
          <p className="muted">Việc khẩn chưa xong luôn nằm trên cùng. Bấm vào tiêu đề để xem yêu cầu.</p>
        </div>
        {isStaff && (
          <button
            type="button"
            className={writing ? "btn btn-secondary" : "btn btn-primary"}
            aria-expanded={writing}
            onClick={() => {
              setWriting(!writing);
              setMessage("");
            }}
          >
            {writing ? "Đóng" : "Soạn thông báo"}
          </button>
        )}
      </div>

      {message && (
        <div className="alert alert-success" role="status">
          {message}
        </div>
      )}

      {writing ? (
        <NoticeForm
          onSent={(notice) => {
            setWriting(false);
            setTab("sent");
            setMessage(`Đã gửi “${notice.title}” cho ${notice.recipients} người.`);
          }}
        />
      ) : (
        <>
          {isStaff && (
            <div className="study-tabs" role="group" aria-label="Loại thông báo">
              {TABS.map(([value, label]) => (
                <button key={value} type="button" aria-pressed={tab === value} onClick={() => setTab(value)}>
                  {label}
                </button>
              ))}
            </div>
          )}
          {tab === "inbox" ? <Inbox /> : <Sent />}
        </>
      )}
    </div>
  );
}
