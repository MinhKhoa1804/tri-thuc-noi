// Trang Tìm kiếm toàn văn: ô tìm kiếm, lọc theo học phần, hiển thị snippet <mark> an toàn.
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import * as api from "../api.js";
import SafeSnippet from "../components/SafeSnippet.jsx";

const MAX_RESULTS = 20;
const SUGGESTIONS = ["sắp xếp nhanh", "đệ quy", "ngăn xếp", "JOIN"];

export default function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const urlQuery = searchParams.get("q") || "";
  const urlCourseId = searchParams.get("course_id") || "";

  const [queryInput, setQueryInput] = useState(urlQuery);
  const [courses, setCourses] = useState([]);
  const [loadingCourses, setLoadingCourses] = useState(true);
  const [coursesError, setCoursesError] = useState("");

  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);
  const [error, setError] = useState("");

  // Đánh số lượt gọi để bỏ qua câu trả lời cũ khi người dùng đổi từ khoá/học phần liên tiếp.
  const latestFetch = useRef(0);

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

  const runSearch = useCallback(async (q, courseId) => {
    const trimmed = q.trim();
    const turn = ++latestFetch.current;

    if (!trimmed) {
      setResults([]);
      setHasSearched(false);
      setError("");
      setLoading(false);
      return;
    }

    setLoading(true);
    setHasSearched(true);
    setError("");
    try {
      const hits = await api.search(trimmed, {
        course_id: courseId || undefined,
        k: MAX_RESULTS,
      });
      if (turn === latestFetch.current) {
        setResults(Array.isArray(hits) ? hits : []);
      }
    } catch (err) {
      if (turn === latestFetch.current) {
        setResults([]);
        setError(err.message || "Không thể thực hiện tìm kiếm.");
      }
    } finally {
      if (turn === latestFetch.current) {
        setLoading(false);
      }
    }
  }, []);

  // Tự chạy tìm kiếm khi tham số URL thay đổi (mở link /search?q=... hoặc back/forward).
  useEffect(() => {
    runSearch(urlQuery, urlCourseId);
  }, [urlQuery, urlCourseId, runSearch]);

  // Đồng bộ ô nhập khi quay lại/chuyển tiếp lịch sử trình duyệt.
  useEffect(() => {
    setQueryInput(urlQuery);
  }, [urlQuery]);

  function updateParams(nextQ, nextCourseId) {
    const params = new URLSearchParams();
    const trimmed = nextQ.trim();
    if (trimmed) params.set("q", trimmed);
    if (nextCourseId) params.set("course_id", nextCourseId);
    setSearchParams(params);
  }

  function handleSubmit(event) {
    event.preventDefault();
    const trimmed = queryInput.trim();
    if (trimmed === urlQuery && !loading) {
      runSearch(trimmed, urlCourseId);
      return;
    }
    updateParams(trimmed, urlCourseId);
  }

  function handleCourseChange(nextCourseId) {
    updateParams(queryInput, nextCourseId);
  }

  function handleQuickQuery(keyword) {
    setQueryInput(keyword);
    updateParams(keyword, urlCourseId);
  }

  function handleClear() {
    setQueryInput("");
    setSearchParams({});
  }

  const selectedCourse = courses.find((c) => String(c.id) === String(urlCourseId));

  return (
    <div className="search-page">
      <div className="page-header">
        <div>
          <h1>Tìm kiếm toàn văn</h1>
          <p className="muted">
            Tìm nhanh trong nội dung học liệu (hỗ trợ cả tiếng Việt có dấu và không dấu).
          </p>
        </div>
      </div>

      <section className="card search-box-card">
        <form className="search-form" onSubmit={handleSubmit}>
          <input
            type="search"
            className="search-input"
            maxLength={200}
            aria-label="Từ khoá tìm kiếm"
            placeholder="Nhập từ khoá cần tìm (ví dụ: sắp xếp nhanh, quicksort, ngăn xếp)..."
            value={queryInput}
            onChange={(e) => setQueryInput(e.target.value)}
          />

          <select
            className="search-course-select"
            aria-label="Lọc theo học phần"
            value={urlCourseId}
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

          <button type="submit" className="btn btn-primary" disabled={loading}>
            {loading ? "Đang tìm..." : "Tìm kiếm"}
          </button>

          {(queryInput || urlQuery || urlCourseId) && (
            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleClear}
              disabled={loading}
            >
              Xoá lọc
            </button>
          )}
        </form>

        <div className="search-suggestions">
          <span className="muted">Gợi ý:</span>
          {SUGGESTIONS.map((keyword) => (
            <button
              key={keyword}
              type="button"
              className="suggestion-chip"
              onClick={() => handleQuickQuery(keyword)}
            >
              {keyword}
            </button>
          ))}
        </div>
      </section>

      {coursesError && (
        <div className="alert alert-error" role="alert">
          {coursesError}
        </div>
      )}

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}

      {!error && (
        <section className="card list-card">
          {!hasSearched ? (
            <p className="muted list-empty">
              Nhập từ khoá và nhấn <strong>Tìm kiếm</strong> để tra cứu trong học liệu.
            </p>
          ) : loading ? (
            <p className="muted list-empty">Đang tìm kiếm học liệu...</p>
          ) : results.length === 0 ? (
            <div className="list-empty">
              <p className="muted">
                Không tìm thấy kết quả phù hợp cho{" "}
                <strong>“{urlQuery}”</strong>
                {selectedCourse ? ` trong học phần ${selectedCourse.name}` : ""}.
              </p>
            </div>
          ) : (
            <>
              <div className="list-header">
                <h2>
                  Kết quả cho “{urlQuery}”
                  {selectedCourse ? ` · ${selectedCourse.code}` : ""}
                </h2>
                <span className="muted">
                  {results.length < MAX_RESULTS
                    ? `${results.length} kết quả`
                    : `${MAX_RESULTS} kết quả khớp nhất`}
                </span>
              </div>

              <div className="search-results">
                {results.map((hit, index) => (
                  <article
                    key={`${hit.version_id}-${hit.page_no}-${index}`}
                    className="search-hit"
                  >
                    <Link
                      to={`/read/${hit.version_id}/${hit.page_no}`}
                      className="search-hit-link"
                    >
                      <div className="search-hit-header">
                        <h3 className="search-hit-title">{hit.document_title}</h3>
                        <div className="search-hit-meta">
                          <span className="badge badge-neutral">
                            Trang {hit.page_no}
                          </span>
                          <span className="badge badge-accent">
                            Điểm: {typeof hit.score === "number" ? hit.score.toFixed(2) : hit.score}
                          </span>
                        </div>
                      </div>
                      <SafeSnippet text={hit.snippet} />
                      <span className="search-hit-open">Mở trang {hit.page_no} →</span>
                    </Link>
                  </article>
                ))}
              </div>
            </>
          )}
        </section>
      )}
    </div>
  );
}
