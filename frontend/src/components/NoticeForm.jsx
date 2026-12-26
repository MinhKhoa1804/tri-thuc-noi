// Soạn thông báo: điền đủ rồi xem lại, sau đó mới gửi. Gửi rồi thì không sửa được.
import { useEffect, useMemo, useState } from "react";
import * as api from "../api.js";
import NoticeMeta, { UrgentBadge } from "./NoticeMeta.jsx";

const MAX_SHOWN = 20; // danh sách người dài thì lọc bằng ô tìm

const plain = (text) =>
  text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();

/** Thêm hoặc bỏ một mã khỏi danh sách đã chọn. */
const toggle = (list, id) => (list.includes(id) ? list.filter((item) => item !== id) : [...list, id]);

export default function NoticeForm({ onSent }) {
  const [targets, setTargets] = useState(null);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [due, setDue] = useState("");
  const [urgent, setUrgent] = useState(false);
  const [file, setFile] = useState(null);
  const [toAll, setToAll] = useState(false);
  const [classIds, setClassIds] = useState([]);
  const [userIds, setUserIds] = useState([]);
  const [query, setQuery] = useState("");
  const [reviewing, setReviewing] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api
      .listNoticeTargets()
      .then((data) => active && setTargets(data))
      .catch((err) => active && setError(err.message));
    return () => {
      active = false;
    };
  }, []);

  // Người vừa thuộc lớp đã chọn vừa được chọn riêng chỉ tính một lần, giống máy chủ
  const chosen = useMemo(() => {
    if (!targets) return [];
    if (toAll) return targets.people;
    return targets.people.filter(
      (person) => userIds.includes(person.id) || person.class_ids.some((id) => classIds.includes(id))
    );
  }, [targets, toAll, classIds, userIds]);

  const matches = useMemo(() => {
    if (!targets) return [];
    const words = plain(query).split(/\s+/).filter(Boolean);
    return targets.people.filter((person) => {
      const text = plain(`${person.full_name} ${person.username}`);
      return words.every((word) => text.includes(word));
    });
  }, [targets, query]);
  // Người đã chọn luôn hiện, để không quên là đang chọn ai
  const shown = [
    ...matches.filter((person) => userIds.includes(person.id)),
    ...matches.filter((person) => !userIds.includes(person.id)).slice(0, MAX_SHOWN),
  ];

  function review(event) {
    event.preventDefault();
    if (!title.trim() || !body.trim()) return setError("Hãy điền tiêu đề và yêu cầu cụ thể.");
    if (new Date(due) <= new Date()) return setError("Hạn hoàn thành phải ở sau thời điểm hiện tại.");
    if (chosen.length === 0) return setError("Hãy chọn ít nhất một lớp hoặc một người nhận.");
    setError("");
    return setReviewing(true);
  }

  async function send() {
    setSending(true);
    setError("");
    const form = new FormData();
    form.append("title", title.trim());
    form.append("body", body.trim());
    form.append("due_at", new Date(due).toISOString());
    form.append("urgent", String(urgent));
    form.append("to_all", String(toAll));
    if (!toAll) {
      classIds.forEach((id) => form.append("class_ids", id));
      userIds.forEach((id) => form.append("user_ids", id));
    }
    if (file) form.append("file", file);
    try {
      onSent(await api.sendNotice(form));
    } catch (err) {
      setError(err.message || "Không gửi được thông báo.");
      setSending(false);
    }
  }

  const errorBox = error && (
    <div className="alert alert-error" role="alert">
      {error}
    </div>
  );

  if (!targets) return <section className="card notice-form">{errorBox || <p className="muted">Đang tải...</p>}</section>;
  if (targets.people.length === 0) {
    return (
      <section className="card state-card">
        <h2>Chưa có người nhận</h2>
        <p className="muted">
          {targets.can_send_all
            ? "Hệ thống chưa có tài khoản nào khác đang hoạt động."
            : "Bạn chưa phụ trách lớp nào có học viên. Nhờ quản trị viên thêm bạn vào lớp."}
        </p>
      </section>
    );
  }

  if (reviewing) {
    const groups = targets.classes.filter((group) => classIds.includes(group.id)).map((group) => group.code);
    const names = targets.people.filter((person) => userIds.includes(person.id)).map((person) => person.full_name);
    return (
      <section className="card notice-form">
        <h2>Xem lại trước khi gửi</h2>
        <div className="notice-preview">
          <div className="notice-title-row">
            {urgent && <UrgentBadge />}
            <strong>{title.trim()}</strong>
          </div>
          <NoticeMeta notice={{ due_at: new Date(due).toISOString() }} />
          <p className="preserve-lines">{body.trim()}</p>
          {file && <p className="muted">Đính kèm: {file.name}</p>}
        </div>
        <p>
          Gửi tới <strong>{chosen.length} người</strong>: {toAll ? "tất cả mọi người" : [...groups, ...names].join(", ")}.
        </p>
        <p className="muted field-hint">Gửi rồi thì không sửa hay thu hồi được.</p>
        {errorBox}
        <div className="form-actions">
          <button type="button" className="btn btn-secondary" disabled={sending} onClick={() => setReviewing(false)}>
            Sửa lại
          </button>
          <button type="button" className="btn btn-primary" disabled={sending} onClick={send}>
            {sending ? "Đang gửi..." : `Gửi cho ${chosen.length} người`}
          </button>
        </div>
      </section>
    );
  }

  return (
    <form className="card notice-form" onSubmit={review}>
      <div className="form-group">
        <label htmlFor="notice-title">Tiêu đề *</label>
        <input id="notice-title" type="text" maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} required />
      </div>
      <div className="form-group">
        <label htmlFor="notice-body">Yêu cầu cụ thể *</label>
        <textarea
          id="notice-body"
          rows={5}
          maxLength={5000}
          placeholder="Cần làm gì, nộp ở đâu, theo mẫu nào"
          value={body}
          onChange={(e) => setBody(e.target.value)}
          required
        />
      </div>
      <div className="form-grid-2">
        <div className="form-group">
          <label htmlFor="notice-due">Hạn hoàn thành *</label>
          <input id="notice-due" type="datetime-local" value={due} onChange={(e) => setDue(e.target.value)} required />
        </div>
        <div className="form-group">
          <label htmlFor="notice-file">Tệp đính kèm (PDF, DOCX, PPTX)</label>
          {file ? (
            <div className="notice-file">
              <span>{file.name}</span>
              <button type="button" className="btn btn-secondary btn-sm" onClick={() => setFile(null)}>
                Bỏ tệp
              </button>
            </div>
          ) : (
            <input id="notice-file" type="file" accept=".pdf,.docx,.pptx" onChange={(e) => setFile(e.target.files[0] || null)} />
          )}
        </div>
      </div>

      <label className="notice-urgent-choice">
        <input type="checkbox" checked={urgent} onChange={(e) => setUrgent(e.target.checked)} />
        <span>
          <UrgentBadge /> Cần hoàn thiện ngay
          <span className="muted field-hint">Có nhãn “Khẩn” và nằm trên đầu danh sách của người nhận cho tới khi họ làm xong.</span>
        </span>
      </label>

      <fieldset className="admin-checks notice-targets">
        <legend>Gửi cho *</legend>
        {targets.can_send_all && (
          <label>
            <input type="checkbox" checked={toAll} onChange={(e) => setToAll(e.target.checked)} />
            Tất cả mọi người ({targets.people.length})
          </label>
        )}
        {!toAll &&
          targets.classes.map((group) => (
            <label key={group.id} title={group.name}>
              <input type="checkbox" checked={classIds.includes(group.id)} onChange={() => setClassIds(toggle(classIds, group.id))} />
              {group.code} ({targets.people.filter((person) => person.class_ids.includes(group.id)).length})
            </label>
          ))}
      </fieldset>

      {!toAll && (
        <details className="notice-people">
          <summary>Chọn từng người{userIds.length > 0 && ` (đã chọn ${userIds.length})`}</summary>
          <div className="form-group">
            <input
              type="search"
              aria-label="Tìm người nhận"
              placeholder="Tìm theo tên hoặc tên đăng nhập"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && e.preventDefault()}
            />
          </div>
          <div className="admin-checks">
            {shown.map((person) => (
              <label key={person.id}>
                <input type="checkbox" checked={userIds.includes(person.id)} onChange={() => setUserIds(toggle(userIds, person.id))} />
                {person.full_name} <span className="muted">({person.username})</span>
              </label>
            ))}
          </div>
          {matches.length === 0 && <p className="muted">Không có ai khớp.</p>}
          {matches.length > shown.length && (
            <p className="muted field-hint">Còn {matches.length - shown.length} người nữa, gõ tên để tìm.</p>
          )}
        </details>
      )}

      {errorBox}
      <div className="form-actions">
        <button type="submit" className="btn btn-primary">
          Xem lại
        </button>
      </div>
    </form>
  );
}
