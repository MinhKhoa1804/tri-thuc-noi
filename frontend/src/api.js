// Lớp gọi API duy nhất của frontend theo docs/API_CONTRACT.md.
// Đổi USE_MOCK = false khi backend FastAPI đã sẵn sàng chạy trên cổng 8000 (qua proxy /api).
import {
  MOCK_ANSWERS,
  MOCK_COURSES,
  MOCK_DOCUMENTS,
  MOCK_NOT_FOUND_ANSWER,
  MOCK_QA_LOGS,
  MOCK_SEARCH_HITS,
  MOCK_STATS_OVERVIEW,
  MOCK_TOP_DOCUMENTS,
  MOCK_TOP_TOPICS,
  MOCK_USERS,
  stripPassword,
} from "./mocks/index.js";

export const USE_MOCK = true;

const API_BASE = "/api";
const TOKEN_KEY = "ttn_access_token";

// Bộ nhớ tạm trong phiên cho dữ liệu giả để thao tác thêm/sửa phản ánh ngay.
let mockDocuments = MOCK_DOCUMENTS.map((doc) => ({
  ...doc,
  current_version: { ...doc.current_version },
}));
let mockQaLogs = MOCK_QA_LOGS.map((log) => ({ ...log }));

let unauthorizedHandler = null;

/** Đăng ký hàm xử lý khi phiên hết hạn (401 ngoài /auth/login). Trả về hàm huỷ đăng ký. */
export function onUnauthorized(handler) {
  unauthorizedHandler = handler;
  return () => {
    if (unauthorizedHandler === handler) {
      unauthorizedHandler = null;
    }
  };
}

function handleUnauthorized() {
  clearToken();
  if (typeof unauthorizedHandler === "function") {
    unauthorizedHandler();
  }
}

export function getToken() {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token) {
  try {
    localStorage.setItem(TOKEN_KEY, token);
  } catch {
    // Bỏ qua lỗi khi trình duyệt chặn localStorage.
  }
}

export function clearToken() {
  try {
    localStorage.removeItem(TOKEN_KEY);
  } catch {
    // Bỏ qua lỗi khi trình duyệt chặn localStorage.
  }
}

function delay(ms = 180) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function normalizeForMatch(text) {
  return String(text || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase()
    .trim();
}

function buildQuery(params = {}) {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      qs.set(key, String(value));
    }
  });
  const str = qs.toString();
  return str ? `?${str}` : "";
}

function createError(message, status = 400) {
  const err = new Error(message);
  err.status = status;
  return err;
}

async function request(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = getToken();
  if (token && !headers.Authorization) {
    headers.Authorization = `Bearer ${token}`;
  }

  const isFormData = options.body instanceof FormData;
  if (!isFormData && options.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 204) {
    return null;
  }

  let data = null;
  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    data = await res.json();
  }

  if (!res.ok) {
    if (res.status === 401 && path !== "/auth/login") {
      handleUnauthorized();
    }
    const detail = data?.detail || `Lỗi máy chủ (mã ${res.status}).`;
    throw createError(detail, res.status);
  }

  return data;
}

function requireMockUser() {
  const token = getToken();
  if (!token || !token.startsWith("mock-token-")) {
    handleUnauthorized();
    throw createError("Phiên đăng nhập không hợp lệ hoặc đã hết hạn.", 401);
  }
  const username = token.replace("mock-token-", "");
  const found = MOCK_USERS.find((u) => u.username === username);
  if (!found) {
    handleUnauthorized();
    throw createError("Không tìm thấy tài khoản tương ứng.", 401);
  }
  return stripPassword(found);
}

function requireMockRole(allowedRoles) {
  const user = requireMockUser();
  if (!allowedRoles.includes(user.role)) {
    throw createError("Bạn không có quyền thực hiện thao tác này.", 403);
  }
  return user;
}

// ---------- Xác thực ----------

export async function login(username, password) {
  if (USE_MOCK) {
    await delay(220);
    const trimmed = String(username || "").trim();
    const matched = MOCK_USERS.find(
      (u) => u.username === trimmed && u.password === password
    );
    if (!matched) {
      throw createError("Tên đăng nhập hoặc mật khẩu không đúng.", 401);
    }
    const payload = {
      access_token: `mock-token-${matched.username}`,
      token_type: "bearer",
    };
    setToken(payload.access_token);
    return payload;
  }

  const data = await request("/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
  if (data?.access_token) {
    setToken(data.access_token);
  }
  return data;
}

export function logout() {
  clearToken();
}

export async function me() {
  if (USE_MOCK) {
    await delay(120);
    return requireMockUser();
  }
  return request("/auth/me");
}

// ---------- Học phần & Tài liệu ----------

export async function listCourses() {
  if (USE_MOCK) {
    await delay();
    requireMockUser();
    return MOCK_COURSES.map((c) => ({
      ...c,
      chapters: c.chapters.map((ch) => ({ ...ch })),
    }));
  }
  return request("/courses");
}

export async function listDocuments({ course_id, chapter_id, q } = {}) {
  if (USE_MOCK) {
    await delay();
    requireMockUser();
    const keyword = normalizeForMatch(q);
    return mockDocuments.filter((doc) => {
      if (course_id && Number(doc.course_id) !== Number(course_id)) return false;
      if (chapter_id && Number(doc.chapter_id) !== Number(chapter_id)) return false;
      if (keyword) {
        const haystack = normalizeForMatch(`${doc.title} ${doc.author} ${doc.license_note}`);
        if (!haystack.includes(keyword)) return false;
      }
      return true;
    });
  }
  return request(`/documents${buildQuery({ course_id, chapter_id, q })}`);
}

export async function uploadDocument(formData) {
  if (USE_MOCK) {
    await delay(300);
    requireMockRole(["lecturer", "admin"]);

    const file = formData.get("file");
    const fileName = file?.name || "tai-lieu.pdf";
    const ext = fileName.includes(".")
      ? fileName.split(".").pop().toLowerCase()
      : "pdf";

    const nextId = mockDocuments.reduce((max, d) => Math.max(max, d.id), 0) + 1;
    const chapterRaw = formData.get("chapter_id");
    const newDoc = {
      id: nextId,
      course_id: Number(formData.get("course_id")),
      chapter_id: chapterRaw ? Number(chapterRaw) : null,
      title: String(formData.get("title") || "Tài liệu mới"),
      author: String(formData.get("author") || "Chưa rõ"),
      kind: String(formData.get("kind") || "bai_giang"),
      license_note: String(formData.get("license_note") || ""),
      current_version: {
        id: 100 + nextId,
        version_no: 1,
        file_type: ext,
        status: "processing",
        uploaded_at: new Date().toISOString().slice(0, 19),
      },
      can_download: true,
    };
    mockDocuments = [newDoc, ...mockDocuments];
    return newDoc;
  }

  return request("/documents", {
    method: "POST",
    body: formData,
  });
}

// ---------- Tìm kiếm & Hỏi đáp ----------

export async function search(q, { course_id, k = 10 } = {}) {
  if (USE_MOCK) {
    await delay(200);
    requireMockUser();
    const keyword = normalizeForMatch(q);
    if (!keyword) return [];

    return MOCK_SEARCH_HITS.filter((hit) => {
      if (course_id && Number(hit.course_id) !== Number(course_id)) return false;
      const text = normalizeForMatch(
        `${hit.document_title} ${hit.snippet.replace(/<\/?mark>/g, "")}`
      );
      return text.includes(keyword);
    })
      .slice(0, Number(k) || 10)
      .map(({ course_id: _cid, ...hit }) => ({ ...hit }));
  }

  return request(`/search${buildQuery({ q, course_id, k })}`);
}

export async function ask(question, course_id) {
  if (USE_MOCK) {
    await delay(350);
    requireMockUser();
    const normalized = normalizeForMatch(question);
    const matched = MOCK_ANSWERS.find((item) =>
      item.keywords.some((kw) => normalized.includes(normalizeForMatch(kw)))
    );
    if (matched) {
      return {
        question,
        text: matched.text,
        found: true,
        citations: matched.citations.map((c) => ({ ...c })),
      };
    }
    return {
      question,
      ...MOCK_NOT_FOUND_ANSWER,
      citations: [],
    };
  }

  const body = { question };
  if (course_id !== undefined && course_id !== null && course_id !== "") {
    body.course_id = Number(course_id);
  }
  return request("/ask", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

// ---------- Xem lại câu hỏi (giảng viên / admin) ----------

export async function listQaLogs({ course_id, flagged, page = 1 } = {}) {
  if (USE_MOCK) {
    await delay();
    requireMockRole(["lecturer", "admin"]);
    const filtered = mockQaLogs.filter((item) => {
      if (course_id && Number(item.course_id) !== Number(course_id)) return false;
      if (flagged === true || flagged === "true") return item.flagged_wrong === true;
      if (flagged === false || flagged === "false") return item.flagged_wrong === false;
      return true;
    });
    const pageSize = 20;
    const start = (Math.max(1, Number(page)) - 1) * pageSize;
    return {
      items: filtered.slice(start, start + pageSize),
      total: filtered.length,
    };
  }

  return request(`/qa-logs${buildQuery({ course_id, flagged, page })}`);
}

export async function flagQaLog(id, { flagged_wrong, note, corrected_answer }) {
  if (USE_MOCK) {
    await delay(200);
    requireMockRole(["lecturer", "admin"]);
    const index = mockQaLogs.findIndex((item) => Number(item.id) === Number(id));
    if (index === -1) {
      throw createError("Không tìm thấy bản ghi câu hỏi.", 404);
    }
    const updated = {
      ...mockQaLogs[index],
      flagged_wrong: Boolean(flagged_wrong),
      flag_note: note !== undefined ? note : mockQaLogs[index].flag_note,
      corrected_answer:
        corrected_answer !== undefined
          ? corrected_answer
          : mockQaLogs[index].corrected_answer,
    };
    mockQaLogs = mockQaLogs.map((item, idx) => (idx === index ? updated : item));
    return updated;
  }

  return request(`/qa-logs/${id}`, {
    method: "PATCH",
    body: JSON.stringify({ flagged_wrong, note, corrected_answer }),
  });
}

// ---------- Thống kê (giảng viên / admin) ----------

export async function statsOverview({ days = 30 } = {}) {
  if (USE_MOCK) {
    await delay();
    requireMockRole(["lecturer", "admin"]);
    return {
      ...MOCK_STATS_OVERVIEW,
      documents: mockDocuments.length,
      visits_by_day: MOCK_STATS_OVERVIEW.visits_by_day.map((row) => ({ ...row })),
    };
  }
  return request(`/stats/overview${buildQuery({ days })}`);
}

export async function statsTopDocuments({ days = 30, limit = 10 } = {}) {
  if (USE_MOCK) {
    await delay();
    requireMockRole(["lecturer", "admin"]);
    return MOCK_TOP_DOCUMENTS.slice(0, Number(limit) || 10).map((row) => ({
      ...row,
    }));
  }
  return request(`/stats/top-documents${buildQuery({ days, limit })}`);
}

export async function statsTopTopics({ days = 30, limit = 10, course_id } = {}) {
  if (USE_MOCK) {
    await delay();
    requireMockRole(["lecturer", "admin"]);
    return MOCK_TOP_TOPICS.filter(
      (item) => !course_id || Number(item.course_id) === Number(course_id)
    )
      .slice(0, Number(limit) || 10)
      .map(({ course_id: _cid, ...item }) => ({
        ...item,
        sample_questions: [...item.sample_questions],
      }));
  }
  return request(`/stats/top-topics${buildQuery({ days, limit, course_id })}`);
}
