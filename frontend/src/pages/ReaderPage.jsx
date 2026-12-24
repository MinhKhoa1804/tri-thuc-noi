// Trang đọc nội dung một trang tài liệu (/read/:versionId/:pageNo).
// Hiển thị văn bản thuần (giữ xuống dòng, không render HTML) và hỗ trợ nhãn OCR.
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import * as api from "../api.js";

export default function ReaderPage() {
  const { versionId, pageNo } = useParams();
  const navigate = useNavigate();

  const [page, setPage] = useState(null);
  const [docTitle, setDocTitle] = useState("");
  const [jumpInput, setJumpInput] = useState(String(pageNo || 1));
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [errorStatus, setErrorStatus] = useState(null);

  // Đánh số lượt gọi để khi bấm chuyển trang nhanh chỉ hiển thị trang bấm sau cùng.
  const latestFetch = useRef(0);
  const lastVersionRef = useRef(null);
  const knownDocIdRef = useRef(null);

  const loadPage = useCallback(async (verId, targetPageNo) => {
    const turn = ++latestFetch.current;
    const isSameVersion = lastVersionRef.current === String(verId);

    setLoading(true);
    setError("");
    setErrorStatus(null);
    if (!isSameVersion) {
      setPage(null);
      setDocTitle("");
      knownDocIdRef.current = null;
    }

    try {
      const data = await api.getPage(verId, targetPageNo);
      if (turn !== latestFetch.current) return;

      lastVersionRef.current = String(verId);
      knownDocIdRef.current = data.document_id;
      setPage(data);
      setJumpInput(String(data.page_no));

    } catch (err) {
      if (turn !== latestFetch.current) return;
      setError(err.message || "Không thể tải nội dung trang tài liệu.");
      setErrorStatus(err.status ?? null);
      if (!isSameVersion || err.status === 404) {
        setPage(null);
      }
    } finally {
      if (turn === latestFetch.current) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    loadPage(versionId, pageNo);
  }, [versionId, pageNo, loadPage]);

  // Lấy tên theo tài liệu, tách khỏi việc tải trang: lật trang nhanh không làm mất tên.
  const documentId = page?.document_id;
  useEffect(() => {
    if (!documentId) return undefined;
    let active = true;
    api
      .getDocument(documentId)
      .then((doc) => {
        if (active) setDocTitle(doc?.title || "");
      })
      .catch(() => {
        // Không chặn việc đọc trang nếu lỗi phụ khi lấy tiêu đề tài liệu.
      });
    return () => {
      active = false;
    };
  }, [documentId]);

  useEffect(() => {
    setJumpInput(String(pageNo || 1));
  }, [pageNo]);

  function goToPage(nextPage) {
    const total = page?.total_pages;
    if (!Number.isInteger(nextPage) || nextPage < 1) return;
    if (total && nextPage > total) return;
    if (String(nextPage) === String(pageNo)) return;
    navigate(`/read/${versionId}/${nextPage}`);
  }

  function handleJumpSubmit(event) {
    event.preventDefault();
    const num = Number(jumpInput.trim());
    if (!Number.isInteger(num) || num < 1) return;
    const clamped = page?.total_pages
      ? Math.min(page.total_pages, num)
      : num;
    goToPage(clamped);
  }

  function handleJumpKeyDown(event) {
    if (event.key === "Enter" && event.nativeEvent.isComposing) {
      event.preventDefault();
    }
  }

  const backToDocId = page?.document_id || knownDocIdRef.current;
  const backUrl = backToDocId ? `/documents/${backToDocId}` : "/";
  const backLabel = backToDocId ? "← Quay lại tài liệu" : "← Quay lại Thư viện";

  const currentPageNo = page?.page_no ?? Number(pageNo);
  const totalPages = page?.total_pages ?? 0;

  return (
    <div className="reader-page">
      <div className="reader-topbar">
        <div className="breadcrumb">
          <Link to={backUrl} className="breadcrumb-link">
            {backLabel}
          </Link>
        </div>

        {docTitle && <span className="reader-doc-title muted">{docTitle}</span>}
      </div>

      {error && (
        <section className="card state-card" role="alert">
          <h2>
            {errorStatus === 404
              ? "Không thể mở trang tài liệu"
              : "Không tải được nội dung trang"}
          </h2>
          <p className="muted">{error}</p>
          <div className="reader-error-actions">
            {errorStatus !== 404 && (
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => loadPage(versionId, pageNo)}
              >
                Thử lại
              </button>
            )}
            <Link to={backUrl} className="btn btn-secondary">
              {backToDocId ? "Quay lại tài liệu" : "Quay lại Thư viện"}
            </Link>
          </div>
        </section>
      )}

      {!error && !page && loading && (
        <section className="card state-card">
          <p className="muted">Đang tải nội dung trang {pageNo}...</p>
        </section>
      )}

      {!error && page && (
        <>
          <section className="card reader-toolbar" aria-label="Điều hướng trang">
            <div className="reader-page-info">
              <h1>
                Trang {currentPageNo} / {totalPages}
              </h1>
              {page.from_ocr && (
                <span className="badge badge-accent">
                  Nhận dạng từ ảnh (OCR)
                </span>
              )}
              {loading && (
                <span className="muted reader-loading-tag">Đang tải...</span>
              )}
            </div>

            <div className="reader-nav-controls">
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => goToPage(currentPageNo - 1)}
                disabled={currentPageNo <= 1}
              >
                ← Trang trước
              </button>

              <form className="reader-jump-form" onSubmit={handleJumpSubmit}>
                <label htmlFor="reader-jump-input" className="muted">
                  Tới trang
                </label>
                <input
                  id="reader-jump-input"
                  type="number"
                  min={1}
                  max={totalPages || undefined}
                  value={jumpInput}
                  onChange={(e) => setJumpInput(e.target.value)}
                  onKeyDown={handleJumpKeyDown}
                />
                <button type="submit" className="btn btn-secondary btn-sm">
                  Đi
                </button>
              </form>

              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => goToPage(currentPageNo + 1)}
                disabled={totalPages > 0 && currentPageNo >= totalPages}
              >
                Trang sau →
              </button>
            </div>
          </section>

          <article
            className={`card reader-content-card ${loading ? "reader-loading" : ""}`}
            aria-busy={loading}
          >
            {page.text.trim() ? (
              <div className="reader-text">{page.text}</div>
            ) : (
              <p className="muted">Trang này không có chữ (trang trắng hoặc chỉ có hình).</p>
            )}
          </article>
        </>
      )}
    </div>
  );
}
