// Thống kê: học viên nào đã làm trắc nghiệm của từng bộ ôn tập, mấy điểm, ai chưa làm.
import { useCallback, useEffect, useState } from "react";
import * as api from "../api.js";
import { formatLocalDateTime } from "./DocumentMeta.jsx";
import LoadError from "./LoadError.jsx";

function useLoad(fetcher) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [turn, setTurn] = useState(0);

  useEffect(() => {
    let active = true;
    setError("");
    fetcher().then(
      (result) => active && setData(result),
      (err) => active && setError(err.message || "Không tải được số liệu.")
    );
    return () => {
      active = false;
    };
  }, [fetcher, turn]);

  return { data, error, reload: () => setTurn((value) => value + 1) };
}

function Students({ setId }) {
  const { data, error, reload } = useLoad(useCallback(() => api.statsStudySetStudents(setId), [setId]));
  if (error) return <LoadError message={error} onRetry={reload} />;
  if (!data) return <p className="muted">Đang tải...</p>;
  if (data.length === 0) return <p className="muted">Chưa có học viên nào được xem tài liệu của bộ này.</p>;
  return (
    <div className="table-wrap">
      <table className="data-table wide-table">
        <thead>
          <tr>
            <th>Học viên</th>
            <th>Lớp</th>
            <th>Điểm cao nhất</th>
            <th>Số lần làm</th>
            <th>Lần gần nhất</th>
          </tr>
        </thead>
        <tbody>
          {data.map((row) => (
            <tr key={row.username}>
              <td>
                {row.full_name} <span className="muted">({row.username})</span>
              </td>
              <td>{row.classes.join(", ") || "—"}</td>
              <td>
                {row.attempts > 0 ? (
                  <strong>
                    {row.best_correct}/{row.best_total}
                  </strong>
                ) : (
                  <span className="badge badge-warn">Chưa làm</span>
                )}
              </td>
              <td>{row.attempts}</td>
              <td>{row.last_at ? formatLocalDateTime(row.last_at) : "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function StudyTracking() {
  const { data, error, reload } = useLoad(api.statsStudySets);
  const [openId, setOpenId] = useState(null);

  if (error) return <LoadError message={error} onRetry={reload} />;
  if (!data) return <p className="muted">Đang tải...</p>;
  if (data.length === 0) {
    return (
      <section className="card state-card">
        <h2>Chưa có bộ ôn tập nào để theo dõi</h2>
        <p className="muted">Tạo bộ ở trang Ôn tập rồi công bố, kết quả của học viên sẽ hiện ở đây.</p>
      </section>
    );
  }
  return (
    <ul className="notice-list">
      {data.map((row) => {
        const open = openId === row.id;
        return (
          <li key={row.id} className="card notice-item">
            <button type="button" className="notice-head" aria-expanded={open} onClick={() => setOpenId(open ? null : row.id)}>
              <span className="notice-title-row">
                <span>{row.title}</span>
                <span className={`badge ${row.done > 0 && row.done === row.students ? "badge-accent" : "badge-neutral"}`}>
                  {row.done}/{row.students} học viên đã làm
                </span>
                {row.average !== null && <span className="badge">Trung bình {Math.round(row.average * 100)}%</span>}
                {!row.published && <span className="badge badge-warn">Đã ngừng công bố</span>}
              </span>
              <span aria-hidden="true">{open ? "▴" : "▾"}</span>
            </button>
            <p className="muted notice-meta">
              <span>Tài liệu: {row.document_title}</span>
              <span>Người tạo: {row.creator}</span>
              <span>Tạo lúc {formatLocalDateTime(row.created_at)}</span>
            </p>
            {open && (
              <div className="notice-body">
                <Students setId={row.id} />
              </div>
            )}
          </li>
        );
      })}
    </ul>
  );
}
