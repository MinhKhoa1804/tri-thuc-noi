// Nhập danh sách học viên của một lớp từ tệp Excel: chọn tệp, xem trước, rồi mới ghi.
import { useEffect, useRef, useState } from "react";
import * as api from "../api.js";

const STATUS = {
  new: { label: "Tạo tài khoản", badge: "badge badge-accent" },
  add: { label: "Thêm vào lớp", badge: "badge badge-accent" },
  member: { label: "Đã ở trong lớp", badge: "badge badge-neutral" },
  error: { label: "Bỏ qua", badge: "badge badge-warn" },
};

export default function RosterImport({ group, onImported, onClose }) {
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null); // kết quả xem trước, hoặc kết quả đã nhập khi done = true
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const panel = useRef(null);
  const latest = useRef(0); // chọn tệp khác trong lúc chờ thì bỏ câu trả lời của tệp cũ

  useEffect(() => {
    panel.current.scrollIntoView({ block: "center" });
    return () => {
      latest.current = -1;
    };
  }, []);

  async function send(chosen, confirm) {
    const ticket = ++latest.current;
    setBusy(true);
    setError("");
    try {
      const data = await api.importRoster(group.id, chosen, confirm);
      // Mật khẩu chỉ có trong câu trả lời này, nên tải tệp về ngay cả khi khung đã đóng
      if (data.accounts_file) api.saveAccountsFile(data.accounts_file, group.code);
      if (data.done) onImported();
      if (ticket === latest.current) setResult(data);
    } catch (err) {
      if (ticket === latest.current) setError(err.message || "Không đọc được tệp.");
    } finally {
      if (ticket === latest.current) setBusy(false);
    }
  }

  function choose(event) {
    const chosen = event.target.files[0];
    if (!chosen) return;
    setFile(chosen);
    setResult(null);
    send(chosen, false);
  }

  const count = (status) => (result ? result.rows.filter((row) => row.status === status).length : 0);
  const willChange = count("new") + count("add");

  return (
    <div className="admin-form stack-form" ref={panel}>
      <h3>Nhập học viên vào lớp {group.code}</h3>
      {!result?.done && (
        <>
          <p className="muted">
            Tệp .xlsx có cột “Mã học viên” (hoặc MSSV) và cột “Họ tên” (hoặc hai cột “Họ đệm”, “Tên”). Tối đa 300 học
            viên. Mã học viên được dùng làm tên đăng nhập.
          </p>
          <div className="form-group">
            <label htmlFor="roster-file">Chọn tệp Excel</label>
            <input
              id="roster-file"
              type="file"
              accept=".xlsx"
              disabled={busy}
              onClick={(event) => {
                event.target.value = ""; // sửa tệp rồi chọn lại đúng tệp đó vẫn đọc lại
              }}
              onChange={choose}
            />
          </div>
        </>
      )}
      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}
      {busy && <p role="status">{result ? "Đang tạo tài khoản, có thể mất vài chục giây..." : "Đang đọc tệp..."}</p>}

      {result && (
        <>
          <div className={result.done ? "alert alert-success" : "alert alert-info"} role="status">
            {result.done ? "Đã nhập xong: " : "Xem trước, chưa ghi gì: "}
            {count("new")} tài khoản mới, {count("add")} người thêm vào lớp, {count("member")} người đã ở trong lớp,{" "}
            {count("error")} dòng bỏ qua.
          </div>
          {result.accounts_file && (
            <p>
              <strong>Tệp tài khoản đã được tải về máy.</strong> Hãy giữ lại tệp: mật khẩu ban đầu chỉ hiện một lần, hệ
              thống không lưu lại.
            </p>
          )}
          <div className="table-wrap roster-rows">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Dòng</th>
                  <th>Mã học viên</th>
                  <th>Họ tên</th>
                  <th>Kết quả</th>
                </tr>
              </thead>
              <tbody>
                {result.rows.map((row) => (
                  <tr key={row.line}>
                    <td>{row.line}</td>
                    <td>{row.username || "—"}</td>
                    <td>{row.full_name || "—"}</td>
                    <td>
                      <span className={STATUS[row.status].badge}>{STATUS[row.status].label}</span>
                      {row.note && <div className="muted">{row.note}</div>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      <div className="form-actions">
        <button type="button" className="btn btn-secondary" onClick={onClose} disabled={busy}>
          {result?.done ? "Đóng" : "Huỷ"}
        </button>
        {result?.accounts_file && (
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => api.saveAccountsFile(result.accounts_file, group.code)}
          >
            Tải lại tệp tài khoản
          </button>
        )}
        {result && !result.done && (
          <button
            type="button"
            className="btn btn-primary"
            disabled={busy || willChange === 0}
            onClick={() => send(file, true)}
          >
            {willChange ? `Nhập ${willChange} học viên` : "Không có ai để nhập"}
          </button>
        )}
      </div>
    </div>
  );
}
