// Trang Xem lại câu hỏi (dành cho giảng viên & quản trị viên): lọc, phân trang 20 câu/trang,
// dùng lại AnswerText và CitationPanel, đánh dấu sai kèm ghi chú và câu trả lời đúng.
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import * as api from "../api.js";
import AnswerText from "../components/AnswerText.jsx";
import CitationPanel from "../components/CitationPanel.jsx";
import { formatLocalDateTime } from "../components/DocumentMeta.jsx";
import QaFlagForm from "../components/QaFlagForm.jsx";

const PAGE_SIZE = 20;

export default function ReviewPage() {
  const [courses, setCourses] = useState([]);
  const [loadingCourses, setLoadingCourses] = useState(true);
  const [coursesError, setCoursesError] = useState("");

  const [courseFilter, setCourseFilter] = useState("");
  const [flaggedFilter, setFlaggedFilter] = useState("");
  const [page, setPage] = useState(1);

  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  // Form đang mở theo id bản ghi; không ghi đè draft khi danh sách tải lại.
  const [editingId, setEditingId] = useState(null);
  const [activeSource, setActiveSource] = useState({ logId: null, index: null });

  const latestFetch = useRef(0);
  const citationPanelRef = useRef(null);

  useEffect(() => {
    let active = true;
    async function loadCourses() {
      setLoadingCourses(true);
      setCoursesError("");
      try {
        const list = await api.listCourses();
        if (active) setCourses(list);
      } catch (err) {
        if (active) {
          setCoursesError(err.message || "Không tải được danh sách học phần.");
        }
      } finally {
        if (active) setLoadingCourses(false);
      }
    }
    loadCourses();
    return () => {
      active = false;
    };
  }, []);

  const loadLogs = useCallback(async () => {
    const turn = ++latestFetch.current;
    setLoading(true);
    setError("");
    try {
      const flaggedParam =
        flaggedFilter === "true"
          ? true
          : flaggedFilter === "false"
            ? false
            : undefined;
      const data = await api.listQaLogs({
        course_id: courseFilter || undefined,
        flagged: flaggedParam,
        page,
      });
      if (turn === latestFetch.current) {
        const nextItems = Array.isArray(data?.items) ? data.items : [];
        const nextTotal = typeof data?.total === "number" ? data.total : 0;
        setItems(nextItems);
        setTotal(nextTotal);
        // Trang cuối vừa hết câu (câu cuối bị lọc đi sau khi đánh dấu): lùi về trang còn dữ liệu.
        const lastPage = Math.max(1, Math.ceil(nextTotal / PAGE_SIZE));
        if (nextItems.length === 0 && page > lastPage) setPage(lastPage);
      }
    } catch (err) {
      if (turn === latestFetch.current) {
        // Giữ danh sách đang hiện: gỡ đi sẽ làm mất bản nháp trong form đánh giá
        setError(err.message || "Không tải được nhật ký câu hỏi.");
      }
    } finally {
      if (turn === latestFetch.current) {
        setLoading(false);
      }
    }
  }, [courseFilter, flaggedFilter, page]);

  useEffect(() => {
    loadLogs();
  }, [loadLogs]);

  const courseMap = useMemo(() => {
    const map = {};
    courses.forEach((c) => {
      map[c.id] = c;
    });
    return map;
  }, [courses]);

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  // Đổi bộ lọc hoặc trang: xoá danh sách cũ để màn hình không hiện kết quả của bộ lọc trước.
  // Nút "Làm mới" thì giữ danh sách trong lúc tải, nhờ đó form đang nhập không bị gỡ.
  function goToPage(nextPage) {
    setItems([]);
    setEditingId(null);
    setPage(nextPage);
  }

  function handleCourseChange(nextVal) {
    setCourseFilter(nextVal);
    goToPage(1);
    setNotice("");
  }

  function handleFlaggedChange(nextVal) {
    setFlaggedFilter(nextVal);
    goToPage(1);
    setNotice("");
  }

  function handleResetFilters() {
    setCourseFilter("");
    setFlaggedFilter("");
    goToPage(1);
    setNotice("");
  }

  function handleSelectCitation(logId, citationIndex) {
    setActiveSource({ logId, index: citationIndex });
    // Trên điện thoại, cuộn khung trích dẫn vào tầm nhìn sau khi người dùng bấm [i].
    requestAnimationFrame(() => {
      citationPanelRef.current?.scrollIntoView({
        behavior: "smooth",
        block: "nearest",
      });
    });
  }

  function handleSavedFlag(updated) {
    setItems((prev) =>
      prev.map((item) => (item.id === updated.id ? { ...item, ...updated } : item))
    );
    setEditingId(null);
    setNotice(
      updated.flagged_wrong
        ? `Đã đánh dấu sai câu hỏi #${updated.id}.`
        : `Đã cập nhật đánh giá cho câu hỏi #${updated.id}.`
    );
    // Tải lại khi đang lọc theo trạng thái đánh dấu để danh sách luôn khớp bộ lọc.
    if (flaggedFilter !== "") {
      loadLogs();
    }
  }

  function formatCourseLabel(courseId) {
    if (courseId === null || courseId === undefined) return "Mọi học phần";
    const course = courseMap[courseId];
    return course ? course.code : `Học phần #${courseId}`;
  }

  function formatLatency(latencyMs) {
    if (typeof latencyMs !== "number" || Number.isNaN(latencyMs)) return null;
    return `${(latencyMs / 1000).toFixed(1)} giây`;
  }

  const activeLog = items.find((item) => item.id === activeSource.logId);
  const activeCitations = activeLog?.citations || [];

  return (
    <div className="review-page">
      <div className="page-header">
        <div>
          <h1>Xem lại câu hỏi</h1>
          <p className="muted">
            Kiểm tra nhật ký hỏi đáp, đối chiếu nguồn trích dẫn và đánh dấu câu
            trả lời chưa chính xác.
          </p>
        </div>
      </div>

      <section className="card filter-card">
        <div className="filter-bar">
          <select
            aria-label="Lọc theo học phần"
            value={courseFilter}
            onChange={(e) => handleCourseChange(e.target.value)}
            disabled={loadingCourses}
          >
            <option value="">Tất cả học phần</option>
            {courses.map((course) => (
              <option key={course.id} value={course.id}>
                {course.code} — {course.name}
              </option>
            ))}
          </select>

          <select
            aria-label="Lọc theo trạng thái đánh dấu"
            value={flaggedFilter}
            onChange={(e) => handleFlaggedChange(e.target.value)}
          >
            <option value="">Mọi trạng thái đánh dấu</option>
            <option value="true">Đã đánh dấu sai</option>
            <option value="false">Chưa đánh dấu sai</option>
          </select>

          {(courseFilter || flaggedFilter) && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={handleResetFilters}
            >
              Đặt lại
            </button>
          )}

          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={loadLogs}
            disabled={loading}
          >
            {loading ? "Đang tải..." : "Làm mới"}
          </button>
        </div>
      </section>

      {coursesError && (
        <div className="alert alert-error" role="alert">
          {coursesError}
        </div>
      )}

      {notice && (
        <div className="alert alert-success alert-sticky" role="status">
          {notice}
        </div>
      )}

      {error && (
        <div className="alert alert-error alert-sticky" role="alert">
          {error}
        </div>
      )}

      <div className="review-layout">
        <section className="card list-card" aria-label="Danh sách nhật ký câu hỏi">
          {items.length === 0 && loading ? (
            <p className="muted list-empty">Đang tải nhật ký câu hỏi...</p>
          ) : items.length === 0 && error ? null : items.length === 0 ? (
            <p className="muted list-empty">
              Không có câu hỏi nào phù hợp với bộ lọc hiện tại.
            </p>
          ) : (
            <>
              <div className="list-header">
                <h2>Nhật ký hỏi đáp</h2>
                <span className="muted">
                  Tổng {total} câu · Trang {page}/{totalPages}
                </span>
              </div>

              <div className="qa-list">
                {items.map((log) => {
                  const isEditing = editingId === log.id;
                  const isActiveLog = activeSource.logId === log.id;
                  const latencyText = formatLatency(log.latency_ms);
                  const citations = Array.isArray(log.citations) ? log.citations : [];

                  return (
                    <article
                      key={log.id}
                      className={`qa-item ${log.flagged_wrong ? "qa-item-flagged" : ""}`}
                    >
                      <div className="qa-item-header">
                        <div className="qa-meta-row">
                          <span className="badge badge-neutral">#{log.id}</span>
                          <span className="badge">
                            {formatCourseLabel(log.course_id)}
                          </span>
                          {!log.found && (
                            <span className="badge badge-warn">
                              Không tìm thấy trong học liệu
                            </span>
                          )}
                          {log.flagged_wrong && (
                            <span className="badge status-badge status-failed">
                              Đã đánh dấu sai
                            </span>
                          )}
                        </div>
                        <span className="muted qa-time">
                          {log.user_full_name} · {formatLocalDateTime(log.created_at)}
                          {latencyText ? ` · ${latencyText}` : ""}
                        </span>
                      </div>

                      <h3 className="qa-question">{log.question}</h3>

                      <div className="qa-answer-box">
                        <span className="qa-label muted">Trợ lý trả lời:</span>
                        <AnswerText
                          text={log.answer}
                          citations={citations}
                          activeCitationIndex={isActiveLog ? activeSource.index : null}
                          onSelectCitation={(idx) => handleSelectCitation(log.id, idx)}
                        />
                      </div>

                      {citations.length > 0 && (
                        <div className="chat-sources">
                          <span className="muted">Nguồn:</span>
                          {citations.map((cit, idx) => (
                            <button
                              key={`${cit.version_id}-${cit.page_no}-${idx}`}
                              type="button"
                              className={`citation-chip ${
                                isActiveLog && activeSource.index === idx
                                  ? "active"
                                  : ""
                              }`}
                              onClick={() => handleSelectCitation(log.id, idx)}
                            >
                              [{idx + 1}] {cit.document_title} (tr. {cit.page_no})
                            </button>
                          ))}
                        </div>
                      )}

                      {(log.flag_note || log.corrected_answer) && !isEditing && (
                        <div className="qa-review-note">
                          {log.flag_note && (
                            <p>
                              <strong>Ghi chú:</strong>{" "}
                              <span className="preserve-lines">{log.flag_note}</span>
                            </p>
                          )}
                          {log.corrected_answer && (
                            <p>
                              <strong>Câu trả lời đúng:</strong>{" "}
                              <span className="preserve-lines">
                                {log.corrected_answer}
                              </span>
                            </p>
                          )}
                        </div>
                      )}

                      <div className="qa-item-actions">
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => {
                            setNotice("");
                            setEditingId(isEditing ? null : log.id);
                          }}
                        >
                          {isEditing
                            ? "Đóng đánh giá"
                            : log.flagged_wrong
                              ? "Sửa đánh giá"
                              : "Đánh dấu sai / Ghi chú"}
                        </button>
                      </div>

                      {isEditing && (
                        <QaFlagForm
                          key={log.id}
                          log={log}
                          onSaved={handleSavedFlag}
                          onCancel={() => setEditingId(null)}
                        />
                      )}
                    </article>
                  );
                })}
              </div>

              {totalPages > 1 && (
                <nav className="pagination" aria-label="Phân trang nhật ký câu hỏi">
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => goToPage(Math.max(1, page - 1))}
                    disabled={page <= 1}
                  >
                    ← Trang trước
                  </button>
                  <span className="muted">
                    Trang {page} / {totalPages}
                  </span>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => goToPage(Math.min(totalPages, page + 1))}
                    disabled={page >= totalPages}
                  >
                    Trang sau →
                  </button>
                </nav>
              )}
            </>
          )}
        </section>

        <CitationPanel
          panelRef={citationPanelRef}
          citations={activeCitations}
          selectedIndex={activeSource.index}
          onSelect={(idx) =>
            setActiveSource((prev) => ({ ...prev, index: idx }))
          }
          onClose={() =>
            setActiveSource((prev) => ({ ...prev, index: null }))
          }
        />
      </div>
    </div>
  );
}
