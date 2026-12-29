// Lớp gọi API duy nhất của frontend theo docs/API_CONTRACT.md.
import {
  MOCK_ANSWERS,
  MOCK_CLASSES,
  MOCK_COURSES,
  MOCK_DOCUMENTS,
  MOCK_NOTICES,
  MOCK_NOT_FOUND_ANSWER,
  MOCK_QA_LOGS,
  MOCK_SEARCH_HITS,
  MOCK_SENT_NOTICE,
  MOCK_STUDENT_PROGRESS,
  MOCK_STUDY_PROGRESS,
  MOCK_SPECIAL_PAGES,
  MOCK_STATS_OVERVIEW,
  MOCK_STUDY_SETS,
  MOCK_TOP_DOCUMENTS,
  MOCK_TOP_TOPICS,
  MOCK_USERS,
  MOCK_VERSION_STATUS_META,
  buildMockPageText,
  stripPassword,
} from "./mocks/index.js";

// Dữ liệu thật hay giả tuỳ cách chạy, không sửa ở đây:
//   npm run dev        -> máy chủ thật ở cổng 8000 (qua proxy /api)
//   npm run dev:mock   -> dữ liệu giả, không cần máy chủ (.env.mock)
//   npm run build      -> bản demo với dữ liệu giả cho Render (.env.production)
//   npm run build:real -> bản dùng máy chủ thật, không kèm dữ liệu giả
export const USE_MOCK = import.meta.env.VITE_USE_MOCK === "true";

const API_BASE = "/api";
const TOKEN_KEY = "ttn_access_token";
const MAX_UPLOAD_BYTES = 50 * 1024 * 1024;
const ALLOWED_EXTENSIONS = new Set(["pdf", "docx", "pptx"]);

// Bộ nhớ tạm trong phiên cho dữ liệu giả để thao tác thêm/sửa/cấp quyền phản ánh ngay.
let mockDocuments = MOCK_DOCUMENTS.map((doc) => ({
  ...doc,
  versions: doc.versions.map((v) => ({ ...v })),
  access: doc.access.map((r) => ({ ...r })),
}));
let mockQaLogs = MOCK_QA_LOGS.map((log) => ({ ...log }));
let mockConversations = []; // mất khi tải lại trang, như mọi dữ liệu giả khác
let mockConversationSeq = 0;
const mockNotices = MOCK_NOTICES.map((notice) => ({ ...notice }));
const mockVersionMeta = new Map(
  Object.entries(MOCK_VERSION_STATUS_META).map(([k, v]) => [Number(k), { ...v, pollCount: 0 }])
);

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

/** Như fetch, nhưng báo lỗi mạng bằng tiếng Việt thay vì "Failed to fetch". */
async function send(url, options) {
  try {
    return await fetch(url, options);
  } catch {
    throw createError("Không kết nối được máy chủ. Vui lòng thử lại sau.", 0);
  }
}

/** Gửi yêu cầu kèm token; báo lỗi bằng nội dung máy chủ trả về. Thân phản hồi thành công chưa được đọc. */
async function open(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = getToken();
  if (token && !headers.Authorization) {
    headers.Authorization = `Bearer ${token}`;
  }

  const isFormData = options.body instanceof FormData;
  if (!isFormData && options.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await send(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    const data = await readJson(res);
    // Câu trả lời muộn của phiên cũ không được làm mất phiên vừa đăng nhập lại
    if (res.status === 401 && path !== "/auth/login" && token === getToken()) {
      handleUnauthorized();
    }
    const detail = data?.detail || `Lỗi máy chủ (mã ${res.status}).`;
    throw createError(detail, res.status);
  }

  return res;
}

async function readJson(res) {
  if (res.status === 204) return null; // không có nội dung, nhưng vẫn có thể ghi kiểu JSON
  const contentType = res.headers.get("content-type") || "";
  return contentType.includes("application/json") ? res.json() : null;
}

/** Đọc tệp trong phản hồi; mạng đứt giữa chừng thì báo bằng tiếng Việt. */
async function readBlob(res) {
  try {
    return await res.blob();
  } catch {
    throw createError("Mất kết nối khi đang tải, bạn thử lại.", 0);
  }
}

async function request(path, options) {
  return readJson(await open(path, options));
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

export async function getProfile() {
  if (USE_MOCK) {
    await delay();
    const { username, full_name, role, class_ids } = requireMockUser();
    const classes = MOCK_CLASSES.filter((item) => class_ids.includes(item.id)).map((item) => item.name);
    return { username, full_name, role, classes, email: "", phone: "", bio: "" };
  }
  return request("/auth/profile");
}

/** Chỉ lưu email, điện thoại, giới thiệu; trả về hồ sơ sau khi lưu. */
export const saveProfile = (body) => change("PUT", "/auth/profile", body);

// ---------- Học phần, Lớp & Tài liệu (contract v0.2) ----------

function getMockPermissions(doc, user) {
  if (user.role === "admin" || doc.owner_id === user.id) {
    return { can_view: true, can_download: true, can_manage: true };
  }
  const matched = (doc.access || []).filter((rule) => {
    if (rule.role && rule.role === user.role) return true;
    if (rule.class_id != null && (user.class_ids || []).includes(Number(rule.class_id))) {
      return true;
    }
    return false;
  });
  return {
    can_view: matched.some((r) => r.can_view),
    can_download: matched.some((r) => r.can_view && r.can_download),
    can_manage: false,
  };
}

function toMockDocumentSummary(doc, user) {
  const perms = getMockPermissions(doc, user);
  const sortedVersions = [...doc.versions].sort((a, b) => b.version_no - a.version_no);
  return {
    id: doc.id,
    course_id: doc.course_id,
    chapter_id: doc.chapter_id,
    title: doc.title,
    author: doc.author,
    kind: doc.kind,
    license_note: doc.license_note,
    current_version: { ...sortedVersions[0] },
    can_download: perms.can_download,
    can_manage: perms.can_manage,
  };
}

function toMockDocumentDetail(doc, user) {
  const perms = getMockPermissions(doc, user);
  const sortedVersions = [...doc.versions]
    .sort((a, b) => b.version_no - a.version_no)
    .map((v) => ({ ...v }));
  return {
    ...toMockDocumentSummary(doc, user),
    versions: sortedVersions,
    access: perms.can_manage ? doc.access.map((r) => ({ ...r })) : null,
  };
}

function validateMockUploadFile(file) {
  if (!file) {
    throw createError("Vui lòng chọn tệp tài liệu để tải lên.", 422);
  }
  const fileName = String(file.name || "");
  const ext = fileName.includes(".") ? fileName.split(".").pop().toLowerCase() : "";
  if (!ALLOWED_EXTENSIONS.has(ext)) {
    throw createError("Chỉ hỗ trợ tệp định dạng PDF, DOCX hoặc PPTX.", 415);
  }
  if (typeof file.size === "number" && file.size > MAX_UPLOAD_BYTES) {
    throw createError("Tệp vượt quá dung lượng tối đa 50 MB.", 413);
  }
  return ext;
}

/** Tách tên tệp từ header Content-Disposition (ưu tiên filename*=utf-8''...). */
export function parseFilenameFromContentDisposition(header, fallback = "tai-lieu") {
  if (!header) return fallback;
  const utf8Match = header.match(/filename\*\s*=\s*UTF-8''([^;]+)/i);
  if (utf8Match && utf8Match[1]) {
    try {
      return decodeURIComponent(utf8Match[1].trim().replace(/^["']|["']$/g, ""));
    } catch {
      return utf8Match[1].trim();
    }
  }
  const plainMatch = header.match(/filename\s*=\s*"?([^";]+)"?/i);
  if (plainMatch && plainMatch[1]) {
    return plainMatch[1].trim();
  }
  return fallback;
}

function triggerBrowserDownload(blob, filename) {
  if (typeof window === "undefined" || typeof document === "undefined") {
    return;
  }
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function getMockDocumentOrThrow(id) {
  const doc = mockDocuments.find((item) => Number(item.id) === Number(id));
  if (!doc) {
    throw createError("Không tìm thấy tài liệu hoặc bạn không có quyền xem.", 404);
  }
  return doc;
}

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

export async function listClasses() {
  if (USE_MOCK) {
    await delay(120);
    requireMockRole(["lecturer", "admin"]);
    return MOCK_CLASSES.map((c) => ({ ...c }));
  }
  return request("/classes");
}

export async function listDocuments({ course_id, chapter_id, q } = {}) {
  if (USE_MOCK) {
    await delay();
    const user = requireMockUser();
    const keyword = normalizeForMatch(q);
    return mockDocuments
      .filter((doc) => {
        if (!getMockPermissions(doc, user).can_view) return false;
        if (course_id && Number(doc.course_id) !== Number(course_id)) return false;
        if (chapter_id && Number(doc.chapter_id) !== Number(chapter_id)) return false;
        if (keyword) {
          const haystack = normalizeForMatch(`${doc.title} ${doc.author} ${doc.license_note}`);
          if (!haystack.includes(keyword)) return false;
        }
        return true;
      })
      .map((doc) => toMockDocumentSummary(doc, user));
  }
  return request(`/documents${buildQuery({ course_id, chapter_id, q })}`);
}

export async function getDocument(id) {
  if (USE_MOCK) {
    await delay(160);
    const user = requireMockUser();
    const doc = getMockDocumentOrThrow(id);
    if (!getMockPermissions(doc, user).can_view) {
      throw createError("Không tìm thấy tài liệu hoặc bạn không có quyền xem.", 404);
    }
    return toMockDocumentDetail(doc, user);
  }
  return request(`/documents/${id}`);
}

export async function uploadDocument(formData) {
  if (USE_MOCK) {
    await delay(280);
    const user = requireMockRole(["lecturer", "admin"]);
    const ext = validateMockUploadFile(formData.get("file"));

    const title = String(formData.get("title") || "").trim();
    const author = String(formData.get("author") || "").trim();
    const licenseNote = String(formData.get("license_note") || "").trim();
    const courseId = Number(formData.get("course_id"));
    if (!title || !author || !licenseNote || !courseId) {
      throw createError("Vui lòng điền đầy đủ thông tin bắt buộc của tài liệu.", 422);
    }

    const course = MOCK_COURSES.find((c) => c.id === courseId);
    if (!course) {
      throw createError("Học phần không tồn tại.", 422);
    }

    const chapterRaw = formData.get("chapter_id");
    const chapterId = chapterRaw ? Number(chapterRaw) : null;
    if (chapterId && !course.chapters.some((ch) => ch.id === chapterId)) {
      throw createError("Chương được chọn không thuộc học phần này.", 422);
    }

    const nextId = mockDocuments.reduce((max, d) => Math.max(max, d.id), 0) + 1;
    const nextVersionId =
      mockDocuments.reduce(
        (max, d) => Math.max(max, ...d.versions.map((v) => v.id)),
        100
      ) + 1;

    const newDoc = {
      id: nextId,
      owner_id: user.id,
      course_id: courseId,
      chapter_id: chapterId,
      title,
      author,
      kind: String(formData.get("kind") || "bai_giang"),
      license_note: licenseNote,
      versions: [
        {
          id: nextVersionId,
          version_no: 1,
          file_type: ext,
          status: "pending",
          uploaded_at: new Date().toISOString(),
        },
      ],
      // Tài liệu mới mặc định riêng tư: chỉ người tải lên và admin nhìn thấy.
      access: [],
    };
    mockDocuments = [newDoc, ...mockDocuments];
    return toMockDocumentDetail(newDoc, user);
  }

  return request("/documents", {
    method: "POST",
    body: formData,
  });
}

/** Tài liệu mình được xem đang chứa đúng tệp có mã sha256 này. */
export async function findSameFile(sha256) {
  if (USE_MOCK) return []; // dữ liệu giả không có tệp thật để so
  return request(`/documents/same-file${buildQuery({ sha256 })}`);
}

export async function updateDocument(id, payload = {}) {
  if (USE_MOCK) {
    await delay(200);
    const user = requireMockUser();
    const doc = getMockDocumentOrThrow(id);
    if (!getMockPermissions(doc, user).can_manage) {
      throw createError("Bạn không có quyền chỉnh sửa tài liệu này.", 403);
    }

    const nextCourseId =
      payload.course_id !== undefined ? Number(payload.course_id) : doc.course_id;
    const course = MOCK_COURSES.find((c) => c.id === nextCourseId);
    if (!course) {
      throw createError("Học phần không tồn tại.", 422);
    }

    const nextChapterId =
      payload.chapter_id !== undefined
        ? payload.chapter_id
          ? Number(payload.chapter_id)
          : null
        : doc.chapter_id;
    if (nextChapterId && !course.chapters.some((ch) => ch.id === nextChapterId)) {
      throw createError("Chương được chọn không thuộc học phần này.", 422);
    }

    const nextTitle = payload.title !== undefined ? String(payload.title).trim() : doc.title;
    if (!nextTitle) {
      throw createError("Tiêu đề tài liệu không được để trống.", 422);
    }

    const updated = {
      ...doc,
      title: nextTitle,
      author:
        payload.author !== undefined ? String(payload.author).trim() : doc.author,
      kind: payload.kind !== undefined ? String(payload.kind) : doc.kind,
      license_note:
        payload.license_note !== undefined
          ? String(payload.license_note).trim()
          : doc.license_note,
      course_id: nextCourseId,
      chapter_id: nextChapterId,
    };
    mockDocuments = mockDocuments.map((item) => (item.id === doc.id ? updated : item));
    return toMockDocumentDetail(updated, user);
  }

  return request(`/documents/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function deleteDocument(id) {
  if (USE_MOCK) {
    await delay(200);
    const user = requireMockUser();
    const doc = getMockDocumentOrThrow(id);
    if (!getMockPermissions(doc, user).can_manage) {
      throw createError("Bạn không có quyền xoá tài liệu này.", 403);
    }
    mockDocuments = mockDocuments.filter((item) => item.id !== doc.id);
    return null;
  }

  return request(`/documents/${id}`, {
    method: "DELETE",
  });
}

export async function uploadVersion(id, fileOrFormData) {
  if (USE_MOCK) {
    await delay(260);
    const user = requireMockUser();
    const doc = getMockDocumentOrThrow(id);
    if (!getMockPermissions(doc, user).can_manage) {
      throw createError("Bạn không có quyền tải lên phiên bản mới cho tài liệu này.", 403);
    }

    const file =
      fileOrFormData instanceof FormData ? fileOrFormData.get("file") : fileOrFormData;
    const ext = validateMockUploadFile(file);

    const nextVersionNo = Math.max(...doc.versions.map((v) => v.version_no), 0) + 1;
    const nextVersionId =
      mockDocuments.reduce(
        (max, d) => Math.max(max, ...d.versions.map((v) => v.id)),
        100
      ) + 1;

    const newVersion = {
      id: nextVersionId,
      version_no: nextVersionNo,
      file_type: ext,
      status: "pending",
      uploaded_at: new Date().toISOString(),
    };
    const updated = {
      ...doc,
      versions: [newVersion, ...doc.versions],
    };
    mockDocuments = mockDocuments.map((item) => (item.id === doc.id ? updated : item));
    return toMockDocumentDetail(updated, user);
  }

  const body =
    fileOrFormData instanceof FormData
      ? fileOrFormData
      : (() => {
          const fd = new FormData();
          fd.append("file", fileOrFormData);
          return fd;
        })();

  return request(`/documents/${id}/versions`, {
    method: "POST",
    body,
  });
}

export async function downloadDocument(id, versionNo) {
  if (USE_MOCK) {
    await delay(180);
    const user = requireMockUser();
    const doc = getMockDocumentOrThrow(id);
    const perms = getMockPermissions(doc, user);
    if (!perms.can_view) {
      throw createError("Không tìm thấy tài liệu hoặc bạn không có quyền xem.", 404);
    }
    if (!perms.can_download) {
      throw createError("Bạn chỉ có quyền xem, không được tải tài liệu này.", 403);
    }
    const version = versionNo
      ? doc.versions.find((v) => Number(v.version_no) === Number(versionNo))
      : doc.versions[0];
    if (!version) {
      throw createError("Không tìm thấy phiên bản tài liệu yêu cầu.", 404);
    }
    const safeTitle = doc.title.replace(/[\\/:*?"<>|]+/g, "_");
    // Tệp giả chỉ là văn bản, nên đặt đuôi .txt để mở được
    const filename = `${safeTitle}_v${version.version_no} (dữ liệu giả).txt`;
    const content = `Nội dung giả lập của tài liệu "${doc.title}" (phiên bản ${version.version_no}).\nTác giả: ${doc.author}\nCăn cứ sử dụng: ${doc.license_note}\n`;
    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    triggerBrowserDownload(blob, filename);
    return { filename, size: blob.size };
  }

  const headers = {};
  const token = getToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  const qs = buildQuery({ version_no: versionNo });
  const res = await send(`${API_BASE}/documents/${id}/download${qs}`, {
    method: "GET",
    headers,
  });

  if (!res.ok) {
    if (res.status === 401) {
      handleUnauthorized();
    }
    let detail = `Không thể tải tệp (mã ${res.status}).`;
    const contentType = res.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
      const data = await res.json();
      detail = data?.detail || detail;
    }
    throw createError(detail, res.status);
  }

  const blob = await readBlob(res);
  const cd = res.headers.get("content-disposition");
  const filename = parseFilenameFromContentDisposition(cd, `tai-lieu-${id}`);
  triggerBrowserDownload(blob, filename);
  return { filename, size: blob.size };
}

export async function setAccess(id, rules) {
  if (USE_MOCK) {
    await delay(200);
    const user = requireMockUser();
    const doc = getMockDocumentOrThrow(id);
    if (!getMockPermissions(doc, user).can_manage) {
      throw createError("Bạn không có quyền thay đổi phân quyền tài liệu này.", 403);
    }
    if (!Array.isArray(rules)) {
      throw createError("Danh sách quyền không hợp lệ.", 422);
    }

    const seenKeys = new Set();
    const normalized = rules.map((rule) => {
      const hasRole = rule.role !== null && rule.role !== undefined && rule.role !== "";
      const hasClass =
        rule.class_id !== null && rule.class_id !== undefined && rule.class_id !== "";
      if (hasRole === hasClass) {
        throw createError("Mỗi quy tắc phải chọn đúng một vai trò hoặc một lớp.", 422);
      }
      if (hasRole && !["lecturer", "student"].includes(rule.role)) {
        throw createError("Vai trò phân quyền không hợp lệ.", 422);
      }
      if (hasClass && !MOCK_CLASSES.some((c) => c.id === Number(rule.class_id))) {
        throw createError("Lớp được chọn không tồn tại.", 422);
      }
      const key = hasRole ? `role:${rule.role}` : `class:${Number(rule.class_id)}`;
      if (seenKeys.has(key)) {
        throw createError("Có quy tắc phân quyền bị trùng vai trò hoặc lớp.", 422);
      }
      seenKeys.add(key);

      const canView = Boolean(rule.can_view);
      const canDownload = canView && Boolean(rule.can_download);
      return {
        role: hasRole ? rule.role : null,
        class_id: hasClass ? Number(rule.class_id) : null,
        can_view: canView,
        can_download: canDownload,
      };
    });

    const updated = { ...doc, access: normalized };
    mockDocuments = mockDocuments.map((item) => (item.id === doc.id ? updated : item));
    return null;
  }

  return request(`/documents/${id}/access`, {
    method: "PUT",
    body: JSON.stringify(rules),
  });
}

// ---------- Trạng thái xử lý & đọc nội dung trang (contract v0.4) ----------

function findMockDocAndVersion(versionId) {
  const targetId = Number(versionId);
  for (const doc of mockDocuments) {
    const version = doc.versions.find((v) => Number(v.id) === targetId);
    if (version) return { doc, version };
  }
  return null;
}

function getOrInitMockVersionMeta(version) {
  const id = Number(version.id);
  if (!mockVersionMeta.has(id)) {
    mockVersionMeta.set(id, {
      status: version.status,
      pages: version.status === "ready" ? 6 : 0,
      ocr_pages: 0,
      error: version.status === "failed" ? "Lỗi trích xuất nội dung tệp." : null,
      pollCount: 0,
    });
  }
  return mockVersionMeta.get(id);
}

/** Chỉ dành cho người tải lên và admin: kiểm tra trạng thái xử lý một phiên bản. */
export async function versionStatus(versionId) {
  if (USE_MOCK) {
    await delay(140);
    const user = requireMockUser();
    const found = findMockDocAndVersion(versionId);
    if (!found) {
      throw createError("Không tìm thấy phiên bản tài liệu.", 404);
    }
    const { doc, version } = found;
    if (!getMockPermissions(doc, user).can_manage) {
      throw createError("Bạn không có quyền xem trạng thái xử lý phiên bản này.", 403);
    }
    const meta = getOrInitMockVersionMeta(version);
    // Mô phỏng chuyển trạng thái pending -> processing -> ready khi giao diện poll mỗi 3 giây.
    if (meta.status === "pending") {
      meta.pollCount += 1;
      if (meta.pollCount >= 1) {
        meta.status = "processing";
        version.status = "processing";
      }
    } else if (meta.status === "processing") {
      meta.pollCount += 1;
      if (meta.pollCount >= 2) {
        meta.status = "ready";
        meta.pages = Number(version.id) === 106 ? 10 : 8;
        meta.ocr_pages = Number(version.id) === 106 ? 10 : 1;
        meta.error = null;
        version.status = "ready";
      }
    }
    return {
      status: meta.status,
      pages: meta.pages,
      ocr_pages: meta.ocr_pages,
      error: meta.error,
    };
  }
  return request(`/ingest/versions/${versionId}/status`);
}

/** Đọc nội dung văn bản một trang của phiên bản đã xử lý xong (ai có quyền xem đều đọc được). */
export async function getPage(versionId, pageNo) {
  if (USE_MOCK) {
    await delay(160);
    const user = requireMockUser();
    const found = findMockDocAndVersion(versionId);
    if (!found || !getMockPermissions(found.doc, user).can_view) {
      throw createError("Không tìm thấy trang tài liệu hoặc bạn không có quyền xem.", 404);
    }
    const { doc, version } = found;
    if (version.status !== "ready") {
      throw createError("Phiên bản tài liệu chưa xử lý xong, chưa thể đọc nội dung.", 404);
    }
    const meta = getOrInitMockVersionMeta(version);
    const totalPages = Math.max(1, Number(meta.pages) || 6);
    const requestedPage = Number(pageNo);
    if (!Number.isInteger(requestedPage) || requestedPage < 1 || requestedPage > totalPages) {
      throw createError(`Trang ${pageNo} không tồn tại (tài liệu có ${totalPages} trang).`, 404);
    }
    const special = MOCK_SPECIAL_PAGES[`${version.id}:${requestedPage}`];
    return {
      version_id: version.id,
      document_id: doc.id,
      page_no: requestedPage,
      total_pages: totalPages,
      text:
        special?.text ||
        buildMockPageText(doc.title, version.version_no, requestedPage, totalPages),
      from_ocr: special ? Boolean(special.from_ocr) : Number(version.id) === 106,
    };
  }
  return request(`/ingest/versions/${versionId}/pages/${pageNo}`);
}

/** Xử lý lại phiên bản bị lỗi (chỉ người tải lên và admin). */
// Ảnh trang giống bản gốc. Trả về Blob vì thẻ <img src> không gửi kèm được mã đăng nhập.
// Dữ liệu giả không có ảnh trang (getPage không trả has_image) nên hàm này không có nhánh giả lập.
export async function getPageImage(versionId, pageNo) {
  const res = await send(`${API_BASE}/ingest/versions/${versionId}/pages/${pageNo}/image`, {
    headers: { Authorization: `Bearer ${getToken()}` },
  });
  if (!res.ok) {
    if (res.status === 401) {
      handleUnauthorized();
    }
    throw createError("Không tải được ảnh trang.", res.status);
  }
  return readBlob(res);
}

export async function reprocess(versionId) {
  if (USE_MOCK) {
    await delay(200);
    const user = requireMockUser();
    const found = findMockDocAndVersion(versionId);
    if (!found) {
      throw createError("Không tìm thấy phiên bản tài liệu.", 404);
    }
    const { doc, version } = found;
    if (!getMockPermissions(doc, user).can_manage) {
      throw createError("Bạn không có quyền yêu cầu xử lý lại phiên bản này.", 403);
    }
    if (version.status === "pending" || version.status === "processing") {
      throw createError("Phiên bản này đang được xử lý, vui lòng chờ hoàn tất.", 409);
    }
    const meta = getOrInitMockVersionMeta(version);
    meta.status = "pending";
    meta.error = null;
    meta.pollCount = 0;
    version.status = "pending";
    return { status: "pending" };
  }
  return request(`/ingest/versions/${versionId}/reprocess`, {
    method: "POST",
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

/**
 * Hỏi trợ lý và nhận câu trả lời dần dần. onEvent nhận {type:"reading",pages} rồi {type:"text",text} (toàn bộ
 * phần đã viết tới lúc đó). Trả về {answer, conversation_id}. Huỷ bằng signal chỉ ngừng nghe: máy chủ vẫn
 * trả lời xong và lưu vào lịch sử.
 */
export async function askStream(question, { course_id, conversation_id, signal, onEvent }) {
  if (USE_MOCK) return mockAskStream(question, { course_id, conversation_id, signal, onEvent });

  const lost = "Mất kết nối khi đang trả lời. Câu trả lời có thể vẫn được lưu trong lịch sử, bạn xem lại sau ít phút.";
  const res = await open("/ask/stream", {
    method: "POST",
    body: JSON.stringify({ question, course_id, conversation_id }),
    signal,
  });
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    let part;
    try {
      part = await reader.read();
    } catch {
      throw createError(lost, 0);
    }
    if (part.done) throw createError(lost, 0); // luồng trọn vẹn luôn kết thúc bằng "done" hoặc "error"
    buffer += decoder.decode(part.value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop(); // dòng cuối có thể mới nhận được một nửa
    for (const line of lines) {
      const event = JSON.parse(line);
      if (event.type === "error") throw createError(event.detail, 503);
      if (event.type === "done") return event;
      onEvent(event);
    }
  }
}

async function mockAskStream(question, { course_id, conversation_id, signal, onEvent }) {
  await delay(500);
  const user = requireMockUser();
  const normalized = normalizeForMatch(question);
  const matched = MOCK_ANSWERS.find((item) =>
    item.keywords.some((kw) => normalized.includes(normalizeForMatch(kw)))
  );
  const answer = { question, ...(matched ? { text: matched.text, found: true } : MOCK_NOT_FOUND_ANSWER) };
  answer.citations = (matched?.citations || []).map((c) => ({ ...c }));
  const emit = (event) => !signal?.aborted && onEvent(event);

  if (matched) {
    emit({ type: "reading", pages: answer.citations.map(({ document_title, page_no }) => ({ document_title, page_no })) });
    await delay(1200);
    const sentences = answer.text.split(/(?<=[.!?])\s+/);
    for (let count = 1; count < sentences.length; count += 1) {
      emit({ type: "text", text: sentences.slice(0, count).join(" ") });
      await delay(900);
    }
  }

  let conversation = mockConversations.find((c) => c.id === conversation_id && c.username === user.username);
  if (!conversation && !conversation_id) {
    conversation = { id: ++mockConversationSeq, username: user.username, title: question.slice(0, 80), turns: [] };
    mockConversations.push(conversation);
  }
  if (conversation) {
    conversation.updated_at = new Date().toISOString();
    conversation.turns.push({
      id: ++mockConversationSeq,
      course_id: course_id ?? null,
      question,
      answer: answer.text,
      found: answer.found,
      citations: answer.citations,
      created_at: conversation.updated_at,
    });
  }
  return { type: "done", answer, conversation_id: conversation?.id ?? null };
}

/** Tối đa 4 câu hỏi gợi ý, lấy từ học liệu người dùng được xem. */
export async function listSuggestions(course_id) {
  if (USE_MOCK) {
    await delay();
    return MOCK_ANSWERS.filter((item) => !course_id || item.course_id === Number(course_id)).map((item) => item.question);
  }
  return request(`/ask/suggestions${buildQuery({ course_id })}`);
}

export async function listConversations() {
  if (USE_MOCK) {
    await delay();
    const { username } = requireMockUser();
    return mockConversations
      .filter((c) => c.username === username)
      .map(({ id, title, updated_at }) => ({ id, title, updated_at }))
      .sort((a, b) => b.updated_at.localeCompare(a.updated_at));
  }
  return request("/conversations");
}

export async function getConversation(id) {
  if (USE_MOCK) {
    await delay();
    const { username } = requireMockUser();
    const found = mockConversations.find((c) => c.id === Number(id) && c.username === username);
    if (!found) throw createError("Không tìm thấy cuộc trò chuyện", 404);
    return { id: found.id, title: found.title, updated_at: found.updated_at, turns: found.turns.map((t) => ({ ...t })) };
  }
  return request(`/conversations/${id}`);
}

export async function deleteConversation(id) {
  if (USE_MOCK) {
    await delay();
    const { username } = requireMockUser();
    mockConversations = mockConversations.filter((c) => !(c.id === Number(id) && c.username === username));
    return null;
  }
  return request(`/conversations/${id}`, { method: "DELETE" });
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

/** Mỗi bộ ôn tập: ai tạo, bao nhiêu học viên đã làm. */
export async function statsStudySets() {
  if (USE_MOCK) {
    await delay();
    requireMockRole(["lecturer", "admin"]);
    return MOCK_STUDY_PROGRESS;
  }
  return request("/stats/study-sets");
}

/** Từng học viên của một bộ, ai chưa làm đứng trước. */
export async function statsStudySetStudents(id) {
  if (USE_MOCK) {
    await delay();
    return MOCK_STUDENT_PROGRESS;
  }
  return request(`/stats/study-sets/${id}`);
}

/** Ai đã giao việc gì, bao nhiêu người đã xong. */
export async function statsAssignments(page = 1) {
  if (USE_MOCK) {
    await delay();
    requireMockRole(["lecturer", "admin"]);
    return { items: [{ ...MOCK_SENT_NOTICE, sender: "Giảng viên Nguyễn A" }], total: 1 };
  }
  return request(`/stats/assignments${buildQuery({ page })}`);
}

// ---------- Ôn tập ----------

// Bản dữ liệu giả chỉ để xem: có sẵn một bộ, không sinh hay sửa được vì không có mô hình AI.
function mockStudySets() {
  const user = requireMockUser();
  return MOCK_STUDY_SETS.flatMap((set) => {
    const { doc } = findMockDocAndVersion(set.version_id) || {};
    if (!doc || !getMockPermissions(doc, user).can_view) return [];
    return {
      ...set,
      document_id: doc.id,
      document_title: doc.title,
      course_id: doc.course_id,
      card_count: set.cards.length,
      can_manage: false,
    };
  });
}

function rejectInMock() {
  throw createError("Bản dùng thử không có mô hình AI nên chưa sinh được bộ mới. Bạn xem bộ có sẵn nhé.", 503);
}

export async function listStudySets() {
  if (USE_MOCK) {
    await delay();
    return mockStudySets();
  }
  return request("/study/sets");
}

export async function getStudySet(id) {
  if (USE_MOCK) {
    await delay();
    const found = mockStudySets().find((set) => Number(set.id) === Number(id));
    if (!found) throw createError("Không tìm thấy bộ ôn tập", 404);
    return found;
  }
  return request(`/study/sets/${id}`);
}

/** Gửi các lựa chọn của một lần làm trắc nghiệm để máy chủ chấm và lưu. */
export async function submitStudyAttempt(set, answers) {
  if (USE_MOCK) {
    await delay();
    return { correct: 0, total: set.quiz.length };
  }
  const body = { card_ids: set.cards.map((card) => card.id), answers };
  return request(`/study/sets/${set.id}/attempts`, { method: "POST", body: JSON.stringify(body) });
}

export async function getStudyOutline(documentId) {
  if (USE_MOCK) {
    await delay();
    return rejectInMock();
  }
  return request(`/study/documents/${documentId}/outline`);
}

export async function createStudySet(body) {
  if (USE_MOCK) return rejectInMock();
  return request("/study/sets", { method: "POST", body: JSON.stringify(body) });
}

export async function updateStudySet(id, changes) {
  if (USE_MOCK) return rejectInMock();
  return request(`/study/sets/${id}`, { method: "PATCH", body: JSON.stringify(changes) });
}

export async function deleteStudySet(id) {
  if (USE_MOCK) return rejectInMock();
  return request(`/study/sets/${id}`, { method: "DELETE" });
}

export async function deleteStudyCard(setId, cardId) {
  if (USE_MOCK) return rejectInMock();
  return request(`/study/sets/${setId}/cards/${cardId}`, { method: "DELETE" });
}

export async function deleteStudyPoint(setId, pointId) {
  if (USE_MOCK) return rejectInMock();
  return request(`/study/sets/${setId}/points/${pointId}`, { method: "DELETE" });
}

// ---------- Thông báo ----------

// Bản dùng thử chỉ học viên có tin nhận, giảng viên và quản trị viên có một tin đã gửi.
function mockInbox() {
  if (requireMockUser().role !== "student") return [];
  // Cùng quy tắc với máy chủ: khẩn chưa xong trước (hạn gần trước), còn lại mới nhất trước
  const pending = (n) => n.urgent && !n.done_at;
  return [...mockNotices].sort((a, b) => {
    if (pending(a) !== pending(b)) return pending(a) ? -1 : 1;
    return pending(a) ? new Date(a.due_at) - new Date(b.due_at) : new Date(b.created_at) - new Date(a.created_at);
  });
}

export async function countNotices() {
  if (USE_MOCK) {
    const list = mockInbox();
    return { unread: list.filter((n) => !n.read_at).length, urgent: list.filter((n) => n.urgent && !n.done_at).length };
  }
  return request("/notices/unread");
}

export async function listNotices(page = 1) {
  if (USE_MOCK) {
    await delay();
    const items = mockInbox();
    return { items, total: items.length };
  }
  return request(`/notices${buildQuery({ page })}`);
}

/** `step`: "read" (đã đọc), "received" (đã nhận) hoặc "done" (đã hoàn thành). */
export async function markNotice(id, step) {
  if (USE_MOCK) {
    const steps = ["read", "received", "done"];
    const index = mockNotices.findIndex((n) => n.id === id);
    const updated = { ...mockNotices[index] };
    steps.slice(0, steps.indexOf(step) + 1).forEach((name) => {
      updated[`${name}_at`] ||= new Date().toISOString();
    });
    mockNotices[index] = updated;
    return null;
  }
  return request(`/notices/${id}/step`, { method: "POST", body: JSON.stringify({ step }) });
}

export async function downloadNoticeFile(notice) {
  if (USE_MOCK) return rejectChange();
  const res = await open(`/notices/${notice.id}/file`);
  return triggerBrowserDownload(await readBlob(res), notice.file_name);
}

export async function listNoticeTargets() {
  if (USE_MOCK) {
    await delay();
    const user = requireMockRole(["lecturer", "admin"]);
    const isAdmin = user.role === "admin";
    const mine = (item) => isAdmin || item.class_ids.some((id) => user.class_ids.includes(id));
    return {
      can_send_all: isAdmin,
      classes: MOCK_CLASSES.filter((c) => isAdmin || user.class_ids.includes(c.id)),
      people: MOCK_USERS.filter((u) => u.id !== user.id && mine(u)).map(stripPassword),
    };
  }
  return request("/notices/targets");
}

/** `form` là FormData: title, body, due_at, urgent, to_all, class_ids, user_ids, file. */
export async function sendNotice(form) {
  if (USE_MOCK) return rejectChange();
  return request("/notices", { method: "POST", body: form });
}

export async function listSentNotices(page = 1) {
  if (USE_MOCK) {
    await delay();
    requireMockRole(["lecturer", "admin"]);
    return { items: [MOCK_SENT_NOTICE], total: 1 };
  }
  return request(`/notices/sent${buildQuery({ page })}`);
}

export async function listNoticeRecipients(id) {
  if (USE_MOCK) {
    await delay();
    const { username, full_name } = MOCK_USERS.find((u) => u.role === "student");
    return [{ username, full_name, read_at: null, received_at: null, done_at: null }];
  }
  return request(`/notices/${id}/recipients`);
}

// ---------- Tài khoản và quản trị ----------

function rejectChange() {
  requireMockUser();
  throw createError("Bản dùng thử không lưu thay đổi. Chức năng này chạy trên bản có máy chủ.", 503);
}

/** Gửi thay đổi lên máy chủ; bản dùng thử thì báo không lưu được. */
function change(method, path, body) {
  if (USE_MOCK) return Promise.resolve().then(rejectChange);
  return request(path, { method, body: body === undefined ? undefined : JSON.stringify(body) });
}

/** Đổi mật khẩu của chính mình. Token cũ hết hiệu lực nên phải lưu token mới. */
export async function changePassword(currentPassword, newPassword) {
  const data = await change("POST", "/auth/password", {
    current_password: currentPassword,
    new_password: newPassword,
  });
  setToken(data.access_token);
}

export async function listUsers({ q, role, class_id, page = 1 } = {}) {
  if (USE_MOCK) {
    await delay();
    requireMockRole(["admin"]);
    const keyword = normalizeForMatch(q);
    const items = MOCK_USERS.filter(
      (u) =>
        (!role || u.role === role) &&
        (!class_id || u.class_ids.includes(Number(class_id))) &&
        normalizeForMatch(`${u.username} ${u.full_name}`).includes(keyword)
    ).map((u) => ({ ...stripPassword(u), locked: false }));
    return { items, total: items.length };
  }
  return request(`/admin/users${buildQuery({ q, role, class_id, page })}`);
}

export const createUser = (body) => change("POST", "/admin/users", body);
export const updateUser = (id, changes) => change("PATCH", `/admin/users/${id}`, changes);
/** Chuyển quyền tối cao cho một đồng quản trị viên; `password` là mật khẩu của người đang chuyển. */
export const transferAdmin = (userId, password) =>
  change("POST", "/admin/transfer", { user_id: userId, password });
export const deleteUser = (id) => change("DELETE", `/admin/users/${id}`);

export async function listClassDetails() {
  if (USE_MOCK) {
    await delay();
    requireMockRole(["admin"]);
    return MOCK_CLASSES.map((c) => ({
      ...c,
      member_count: MOCK_USERS.filter((u) => u.class_ids.includes(c.id)).length,
    }));
  }
  return request("/admin/classes");
}

export const saveClass = (body, id) =>
  id ? change("PUT", `/admin/classes/${id}`, body) : change("POST", "/admin/classes", body);
export const deleteClass = (id) => change("DELETE", `/admin/classes/${id}`);

/** Nhập học viên từ tệp Excel. confirm = false chỉ để xem trước, không ghi gì. */
export async function importRoster(classId, file, confirm) {
  if (USE_MOCK) rejectChange();
  const body = new FormData();
  body.append("file", file);
  body.append("confirm", String(confirm));
  return request(`/admin/classes/${classId}/import`, { method: "POST", body });
}

/** Lưu tệp tài khoản (.xlsx dạng base64) do máy chủ trả về. */
export function saveAccountsFile(base64, classCode) {
  const bytes = Uint8Array.from(atob(base64), (char) => char.charCodeAt(0));
  const type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
  triggerBrowserDownload(new Blob([bytes], { type }), `Tai-khoan-${classCode}.xlsx`);
}

export const saveCourse = (body, id) =>
  id ? change("PUT", `/courses/${id}`, body) : change("POST", "/courses", body);
export const deleteCourse = (id) => change("DELETE", `/courses/${id}`);
