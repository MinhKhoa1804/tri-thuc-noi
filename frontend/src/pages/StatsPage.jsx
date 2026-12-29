// Trang Thống kê (dành cho giảng viên & quản trị viên) sử dụng recharts.
// Đọc màu biểu đồ từ biến CSS trong :root để không viết cứng mã màu trong JSX.
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import * as api from "../api.js";
import { isAdmin, useAuth } from "../AuthContext.jsx";
import AssignmentTracking from "../components/AssignmentTracking.jsx";
import LoadError from "../components/LoadError.jsx";
import StudyTracking from "../components/StudyTracking.jsx";

const DAY_OPTIONS = [7, 14, 30, 90];
const TABS = [
  ["overview", "Tổng quan"],
  ["study", "Kết quả ôn tập"],
  ["assignments", "Việc đã giao"],
];

// Biến CSS chứ không phải mã màu, nên biểu đồ tự đổi khi chuyển chế độ sáng/tối
const chartColors = {
  strong: "var(--text)",
  blue: "var(--link)",
  cyan: "var(--brand-cyan)",
  muted: "var(--muted)",
  border: "var(--border)",
};
const tooltipStyle = {
  contentStyle: { background: "var(--surface)", borderColor: "var(--border)" },
  labelStyle: { color: "var(--text)" },
  itemStyle: { color: "var(--text)" },
  cursor: { fill: "var(--hover)", stroke: "var(--border)" },
};

function formatShortDate(isoDate) {
  if (!isoDate) return "";
  const parts = String(isoDate).split("-");
  if (parts.length !== 3) return isoDate;
  return `${parts[2]}/${parts[1]}`;
}

export default function StatsPage() {
  const [tab, setTab] = useState("overview");
  return (
    <div className="stats-page">
      <div className="study-tabs" role="group" aria-label="Loại thống kê">
        {TABS.map(([value, label]) => (
          <button key={value} type="button" aria-pressed={tab === value} onClick={() => setTab(value)}>
            {label}
          </button>
        ))}
      </div>
      {tab === "overview" && <Overview />}
      {tab === "study" && (
        <>
          <TabHeader title="Kết quả ôn tập">
            Học viên nào đã làm hết phần trắc nghiệm của từng bộ. Bấm vào một bộ để xem từng người.
          </TabHeader>
          <StudyTracking />
        </>
      )}
      {tab === "assignments" && (
        <>
          <TabHeader title="Việc đã giao">Ai đã giao việc gì ở trang Thông báo, và bao nhiêu người đã xong.</TabHeader>
          <AssignmentTracking />
        </>
      )}
    </div>
  );
}

function TabHeader({ title, children }) {
  const { user } = useAuth();
  return (
    <div className="page-header">
      <div>
        <h1>{title}</h1>
        <p className="muted">
          {children} {!isAdmin(user) && "Bạn chỉ thấy phần của mình."}
        </p>
      </div>
    </div>
  );
}

function Overview() {
  const [days, setDays] = useState(30);
  const [courseFilter, setCourseFilter] = useState("");
  const [courses, setCourses] = useState([]);

  const [overview, setOverview] = useState(null);
  const [topDocs, setTopDocs] = useState([]);
  const [topTopics, setTopTopics] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const latestFetch = useRef(0);

  const loadCourses = useCallback(async () => {
    try {
      setCourses(await api.listCourses());
    } catch {
      // Bỏ qua lỗi danh sách học phần phụ trợ để không chặn phần thống kê chính.
    }
  }, []);

  useEffect(() => {
    loadCourses();
  }, [loadCourses]);

  const loadStats = useCallback(async () => {
    const turn = ++latestFetch.current;
    setLoading(true);
    setError("");
    try {
      const [ov, docs, topics] = await Promise.all([
        api.statsOverview({ days }),
        api.statsTopDocuments({ days, limit: 8 }),
        api.statsTopTopics({
          days,
          limit: 8,
          course_id: courseFilter || undefined,
        }),
      ]);
      if (turn === latestFetch.current) {
        setOverview(ov);
        setTopDocs(Array.isArray(docs) ? docs : []);
        setTopTopics(Array.isArray(topics) ? topics : []);
      }
    } catch (err) {
      if (turn === latestFetch.current) {
        setOverview(null);
        setTopDocs([]);
        setTopTopics([]);
        setError(err.message || "Không tải được dữ liệu thống kê.");
      }
    } finally {
      if (turn === latestFetch.current) {
        setLoading(false);
      }
    }
  }, [days, courseFilter]);

  useEffect(() => {
    loadStats();
  }, [loadStats]);

  const visitChartData = useMemo(
    () =>
      (overview?.visits_by_day || []).map((row) => ({
        ...row,
        label: formatShortDate(row.date),
      })),
    [overview]
  );

  const docChartData = useMemo(
    () =>
      topDocs.map((row) => ({
        ...row,
        shortTitle:
          row.title && row.title.length > 26
            ? `${row.title.slice(0, 24)}…`
            : row.title,
      })),
    [topDocs]
  );

  const unansweredPercent =
    typeof overview?.unanswered_rate === "number"
      ? `${Math.round(overview.unanswered_rate * 100)}%`
      : "—";

  return (
    <>
      <div className="page-header">
        <div>
          <h1>Thống kê sử dụng</h1>
          <p className="muted">
            Theo dõi lượt truy cập, học liệu được xem/tải nhiều và các chủ đề
            học viên thường hỏi.
          </p>
        </div>

        <div className="stats-controls">
          <select
            aria-label="Chọn khoảng thời gian thống kê"
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
          >
            {DAY_OPTIONS.map((d) => (
              <option key={d} value={d}>
                {d} ngày gần nhất
              </option>
            ))}
          </select>
        </div>
      </div>

      {error && (
        <LoadError
          message={error}
          onRetry={() => {
            loadStats();
            if (courses.length === 0) loadCourses();
          }}
        />
      )}

      {loading && !overview ? (
        <div className="card list-empty">
          <p className="muted">Đang tải số liệu thống kê...</p>
        </div>
      ) : error ? null : (
        <div className="stats-content" aria-busy={loading}>
          <section className="kpi-grid" aria-label="Tổng quan">
            <article className="card kpi-card">
              <span className="kpi-label muted">Tổng tài liệu</span>
              <strong className="kpi-value">{overview?.documents ?? 0}</strong>
            </article>
            <article className="card kpi-card">
              <span className="kpi-label muted">Tổng câu hỏi</span>
              <strong className="kpi-value">{overview?.questions ?? 0}</strong>
            </article>
            <article className="card kpi-card">
              <span className="kpi-label muted">Tỉ lệ chưa trả lời được</span>
              <strong className="kpi-value">{unansweredPercent}</strong>
            </article>
            <article className="card kpi-card">
              <span className="kpi-label muted">Tổng lượt truy cập</span>
              <strong className="kpi-value">
                {visitChartData.reduce((sum, r) => sum + (Number(r.count) || 0), 0)}
              </strong>
            </article>
          </section>

          <section className="card chart-card">
            <div className="section-header">
              <h2>Lượt truy cập theo ngày</h2>
              <span className="muted">{days} ngày gần nhất</span>
            </div>
            {visitChartData.length === 0 ? (
              <p className="muted list-empty">Chưa có dữ liệu lượt truy cập.</p>
            ) : (
              <div className="chart-box">
                <ResponsiveContainer width="100%" height={280}>
                  <LineChart
                    data={visitChartData}
                    margin={{ top: 8, right: 16, left: -12, bottom: 4 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke={chartColors.border} />
                    <XAxis dataKey="label" stroke={chartColors.muted} fontSize={12} />
                    <YAxis
                      allowDecimals={false}
                      stroke={chartColors.muted}
                      fontSize={12}
                    />
                    <Tooltip {...tooltipStyle}
                      labelFormatter={(_label, payload) =>
                        payload?.[0]?.payload?.date || ""
                      }
                    />
                    <Line
                      type="monotone"
                      dataKey="count"
                      name="Lượt truy cập"
                      stroke={chartColors.blue}
                      strokeWidth={2.5}
                      dot={{ r: 4, fill: chartColors.cyan, stroke: chartColors.blue }}
                      activeDot={{ r: 6 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </section>

          <section className="stats-grid-2">
            <article className="card chart-card">
              <div className="section-header">
                <h2>Top tài liệu được xem / tải</h2>
              </div>
              {docChartData.length === 0 ? (
                <p className="muted list-empty">Chưa có dữ liệu tài liệu.</p>
              ) : (
                <div className="chart-box">
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart
                      data={docChartData}
                      layout="vertical"
                      margin={{ top: 4, right: 16, left: 8, bottom: 4 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke={chartColors.border} />
                      <XAxis
                        type="number"
                        allowDecimals={false}
                        stroke={chartColors.muted}
                        fontSize={12}
                      />
                      <YAxis
                        type="category"
                        dataKey="shortTitle"
                        width={120}
                        stroke={chartColors.strong}
                        fontSize={11}
                      />
                      <Tooltip {...tooltipStyle}
                        labelFormatter={(_label, payload) =>
                          payload?.[0]?.payload?.title || ""
                        }
                      />
                      <Legend />
                      <Bar
                        dataKey="views"
                        name="Lượt xem"
                        fill={chartColors.blue}
                        radius={[0, 4, 4, 0]}
                      />
                      <Bar
                        dataKey="downloads"
                        name="Lượt tải"
                        fill={chartColors.cyan}
                        radius={[0, 4, 4, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </article>

            <article className="card chart-card">
              <div className="section-header">
                <h2>Top chủ đề được hỏi nhiều</h2>
              </div>
              <div className="stats-controls">
                <select
                  aria-label="Lọc chủ đề theo học phần"
                  value={courseFilter}
                  onChange={(e) => setCourseFilter(e.target.value)}
                >
                  <option value="">Tất cả học phần</option>
                  {courses.map((course) => (
                    <option key={course.id} value={course.id}>
                      {course.code} — {course.name}
                    </option>
                  ))}
                </select>
              </div>
              {topTopics.length === 0 ? (
                <p className="muted list-empty">Chưa có dữ liệu chủ đề.</p>
              ) : (
                <>
                  <div className="chart-box">
                    <ResponsiveContainer width="100%" height={40 + topTopics.length * 34}>
                      <BarChart
                        data={topTopics}
                        layout="vertical"
                        margin={{ top: 4, right: 16, left: 8, bottom: 4 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke={chartColors.border} />
                        <XAxis
                          type="number"
                          allowDecimals={false}
                          stroke={chartColors.muted}
                          fontSize={12}
                        />
                        <YAxis
                          type="category"
                          dataKey="topic"
                          width={120}
                          stroke={chartColors.strong}
                          fontSize={11}
                          interval={0}
                          tickFormatter={(value) =>
                            String(value).length > 16
                              ? `${String(value).slice(0, 14)}…`
                              : value
                          }
                        />
                        <Tooltip {...tooltipStyle} />
                        <Bar
                          dataKey="count"
                          name="Số câu hỏi"
                          fill={chartColors.strong}
                          radius={[0, 4, 4, 0]}
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>

                  <div className="topic-list">
                    {topTopics.map((item) => (
                      <div key={item.topic} className="topic-item">
                        <div className="topic-header">
                          <strong>{item.topic}</strong>
                          <span className="badge badge-accent">
                            {item.count} câu hỏi
                          </span>
                        </div>
                        {Array.isArray(item.sample_questions) &&
                          item.sample_questions.length > 0 && (
                            <ul className="topic-samples muted">
                              {item.sample_questions.map((q) => (
                                <li key={q}>{q}</li>
                              ))}
                            </ul>
                          )}
                      </div>
                    ))}
                  </div>
                </>
              )}
            </article>
          </section>
        </div>
      )}
    </>
  );
}
