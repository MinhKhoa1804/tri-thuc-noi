// Nhớ chỗ đang dở của từng người (trang đang đọc, lượt ôn tập, bộ lọc Thư viện) ngay trong trình duyệt.
// Đổi máy hoặc đổi trình duyệt thì bắt đầu lại. Trình duyệt chặn bộ nhớ thì chỉ mất phần nhớ, trang vẫn chạy.
const LIMIT = 50; // số tài liệu hoặc bộ ôn tập được nhớ, cũ nhất bị bỏ trước

const keyOf = (kind, userId) => `ttn_${kind}_${userId}`;

/** Danh sách [id, nội dung], mục mới nhất nằm cuối. */
function readAll(kind, userId) {
  try {
    const list = JSON.parse(localStorage.getItem(keyOf(kind, userId)));
    return Array.isArray(list) ? list.filter((item) => Array.isArray(item) && item[1]) : [];
  } catch {
    return [];
  }
}

/** kind: "reading" (đọc tài liệu) hoặc "study" (ôn tập). Chưa có gì thì trả về null. */
export function loadProgress(kind, userId, id) {
  return readAll(kind, userId).find(([key]) => key === Number(id))?.[1] ?? null;
}

/** value là null thì quên mục này. */
export function saveProgress(kind, userId, id, value) {
  const others = readAll(kind, userId).filter(([key]) => key !== Number(id));
  const list = value ? [...others, [Number(id), value]] : others;
  try {
    localStorage.setItem(keyOf(kind, userId), JSON.stringify(list.slice(-LIMIT)));
  } catch {
    // xem đầu tệp
  }
}

/** Trang đang đọc dở của phiên bản này, hoặc null. Có phiên bản mới thì số trang cũ không còn đúng. */
export function readingPage(userId, documentId, versionId) {
  const saved = loadProgress("reading", userId, documentId);
  return saved?.version_id === versionId && Number.isInteger(saved.page) ? saved.page : null;
}

const LIBRARY_KEY = "ttn_library_filter";

/** Bộ lọc Thư viện đang dùng ("?q=...") để "Quay lại Thư viện" mở đúng danh sách vừa xem. Hết khi đóng thẻ. */
export function rememberLibrary(search) {
  try {
    sessionStorage.setItem(LIBRARY_KEY, search);
  } catch {
    // xem đầu tệp
  }
}

export function libraryPath() {
  try {
    return `/${sessionStorage.getItem(LIBRARY_KEY) || ""}`;
  } catch {
    return "/";
  }
}
