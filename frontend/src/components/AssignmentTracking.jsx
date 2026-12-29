// Thống kê: giảng viên nào đã giao việc gì qua trang Thông báo, bao nhiêu người đã xong.
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import * as api from "../api.js";
import LoadError from "./LoadError.jsx";
import { UrgentBadge, formatTime } from "./NoticeMeta.jsx";

const PAGE_SIZE = 50; // theo máy chủ

export default function AssignmentTracking() {
  const [page, setPage] = useState(1);
  const [turn, setTurn] = useState(0);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setError("");
    api.statsAssignments(page).then(
      (result) => active && setData(result),
      (err) => active && setError(err.message || "Không tải được số liệu.")
    );
    return () => {
      active = false;
    };
  }, [page, turn]);

  if (error) return <LoadError message={error} onRetry={() => setTurn(turn + 1)} />;
  if (!data) return <p className="muted">Đang tải...</p>;
  if (data.total === 0) {
    return (
      <section className="card state-card">
        <h2>Chưa có việc nào được giao</h2>
        <p className="muted">Việc giao ở trang Thông báo sẽ hiện ở đây, kèm người giao và số người đã xong.</p>
      </section>
    );
  }
  const pages = Math.ceil(data.total / PAGE_SIZE);
  return (
    <section className="card detail-card">
      <div className="table-wrap">
        <table className="data-table wide-table">
          <thead>
            <tr>
              <th>Việc</th>
              <th>Người giao</th>
              <th>Giao cho</th>
              <th>Giao lúc</th>
              <th>Hạn</th>
              <th>Đã đọc</th>
              <th>Đã xong</th>
            </tr>
          </thead>
          <tbody>
            {data.items.map((row) => (
              <tr key={row.id}>
                <td>
                  <strong>{row.title}</strong> {row.urgent && <UrgentBadge done={row.done === row.recipients} />}
                </td>
                <td>{row.sender}</td>
                <td>{row.audience}</td>
                <td>{formatTime(row.created_at)}</td>
                <td>{formatTime(row.due_at)}</td>
                <td>
                  {row.read}/{row.recipients}
                </td>
                <td>
                  {row.done}/{row.recipients}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {pages > 1 && (
        <div className="pagination">
          <button type="button" className="btn btn-secondary btn-sm" disabled={page <= 1} onClick={() => setPage(page - 1)}>
            Trang trước
          </button>
          <span className="muted">
            Trang {page}/{pages}
          </span>
          <button type="button" className="btn btn-secondary btn-sm" disabled={page >= pages} onClick={() => setPage(page + 1)}>
            Trang sau
          </button>
        </div>
      )}
      <p className="muted">
        “Đã xong” do người nhận tự bấm. Người giao xem tên từng người ở <Link to="/notices">trang Thông báo</Link>, thẻ Đã gửi.
      </p>
    </section>
  );
}
