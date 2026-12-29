// Trang Quản trị: người dùng, lớp, học phần. Chỉ quản trị viên vào được.
import { useCallback, useEffect, useRef, useState } from "react";
import * as api from "../api.js";
import { ROLE_LABELS, isAdmin, useAuth } from "../AuthContext.jsx";
import DeleteButton from "../components/DeleteButton.jsx";
import LoadError from "../components/LoadError.jsx";
import RosterImport from "../components/RosterImport.jsx";

const PAGE_SIZE = 50; // khớp PAGE_SIZE ở backend/app/modules/auth/admin.py

function Field({ id, label, ...props }) {
  return (
    <div className="form-group">
      <label htmlFor={id}>{label}</label>
      <input id={id} type="text" {...props} />
    </div>
  );
}

/** Chạy một thao tác lưu/xoá, khoá nút trong lúc chờ và hiện kết quả. */
function useAction() {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null); // { ok, text }

  async function run(action, success) {
    setBusy(true);
    setMessage(null);
    try {
      await action();
      setMessage({ ok: true, text: success });
      return true;
    } catch (err) {
      setMessage({ ok: false, text: err.message || "Không thực hiện được." });
      return false;
    } finally {
      setBusy(false);
    }
  }

  const notice = message && (
    <div className={`alert alert-sticky ${message.ok ? "alert-success" : "alert-error"}`} role="alert">
      {message.text}
    </div>
  );
  return { busy, run, notice };
}

/** Tải một danh sách, có hàm tải lại sau khi sửa. */
function useList(fetcher) {
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");
  const reload = useCallback(async () => {
    try {
      setItems(await fetcher());
      setError("");
    } catch (err) {
      setError(err.message || "Không tải được danh sách.");
    }
  }, [fetcher]);
  useEffect(() => {
    reload();
  }, [reload]);
  const status = error ? (
    <LoadError message={error} onRetry={reload} />
  ) : (
    !items && <p className="muted">Đang tải...</p>
  );
  return { items, reload, status };
}

/** Khung form thêm/sửa. Nằm trên bảng nên khi mở thì cuộn tới, vì nút Sửa có thể ở cuối bảng. */
function EditForm({ title, onSubmit, children }) {
  const ref = useRef(null);
  useEffect(() => {
    ref.current.scrollIntoView({ block: "center" });
    ref.current.querySelector("input").focus({ preventScroll: true });
  }, []);
  return (
    <form
      ref={ref}
      className="admin-form stack-form"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit();
      }}
    >
      <h3>{title}</h3>
      {children}
    </form>
  );
}

function FormButtons({ busy, onCancel }) {
  return (
    <div className="form-actions">
      <button type="button" className="btn btn-secondary" onClick={onCancel} disabled={busy}>
        Huỷ
      </button>
      <button type="submit" className="btn btn-primary" disabled={busy}>
        {busy ? "Đang lưu..." : "Lưu"}
      </button>
    </div>
  );
}

// ---------- Người dùng ----------

function UserForm({ initial, isSelf, canAddAdmin, classes, busy, onSave, onCancel }) {
  const [form, setForm] = useState({
    username: initial?.username || "",
    full_name: initial?.full_name || "",
    role: initial?.role || "student",
    class_ids: initial?.class_ids || [],
    password: "",
  });
  // Quyền tối cao chỉ đổi qua nút Chuyển quyền, nên không nằm trong danh sách, trừ khi đang sửa chính người đó
  const roles = Object.keys(ROLE_LABELS).filter(
    (role) => role === initial?.role || (role !== "admin" && (role !== "co_admin" || canAddAdmin))
  );
  const set = (name) => (event) => setForm({ ...form, [name]: event.target.value });

  function handleSubmit() {
    const { username, password, ...body } = form;
    if (!initial) body.username = username.trim();
    if (password) body.password = password;
    onSave(body);
  }

  function toggleClass(id) {
    const has = form.class_ids.includes(id);
    setForm({ ...form, class_ids: has ? form.class_ids.filter((item) => item !== id) : [...form.class_ids, id] });
  }

  return (
    <EditForm title={initial ? `Sửa tài khoản ${initial.username}` : "Thêm người dùng"} onSubmit={handleSubmit}>
      <div className="form-grid-2">
        {!initial && (
          <Field
            id="user-username"
            label="Tên đăng nhập *"
            value={form.username}
            onChange={set("username")}
            pattern="[A-Za-z0-9._\-]{3,64}"
            title="Từ 3 ký tự, chỉ gồm chữ không dấu, số, dấu chấm, gạch ngang, gạch dưới"
            autoComplete="off"
            required
          />
        )}
        <Field
          id="user-name"
          label="Họ tên *"
          value={form.full_name}
          onChange={set("full_name")}
          maxLength={128}
          required
        />
        <div className="form-group">
          <label htmlFor="user-role">Vai trò *</label>
          <select id="user-role" value={form.role} onChange={set("role")} disabled={isSelf}>
            {roles.map((role) => (
              <option key={role} value={role}>
                {ROLE_LABELS[role]}
              </option>
            ))}
          </select>
        </div>
        <Field
          id="user-password"
          label={initial ? "Mật khẩu mới (bỏ trống nếu giữ nguyên)" : "Mật khẩu ban đầu, từ 8 ký tự *"}
          type="password"
          value={form.password}
          onChange={set("password")}
          minLength={8}
          maxLength={72}
          autoComplete="new-password"
          required={!initial}
        />
      </div>
      {initial?.locked && <p className="muted">Tài khoản đang bị khoá. Đặt mật khẩu mới để mở khoá.</p>}
      {classes.length > 0 && (
        <fieldset className="admin-checks">
          <legend>Lớp</legend>
          {classes.map((item) => (
            <label key={item.id}>
              <input
                type="checkbox"
                checked={form.class_ids.includes(item.id)}
                onChange={() => toggleClass(item.id)}
              />
              {item.code}
            </label>
          ))}
        </fieldset>
      )}
      <FormButtons busy={busy} onCancel={onCancel} />
    </EditForm>
  );
}

function TransferForm({ target, busy, onSave, onCancel }) {
  const [password, setPassword] = useState("");
  return (
    <EditForm title={`Chuyển quyền tối cao cho ${target.full_name} (${target.username})`} onSubmit={() => onSave(password)}>
      <p>
        Bạn sẽ thành đồng quản trị viên và không tự lấy lại quyền được. Chỉ {target.username} mới chuyển lại được cho
        bạn.
      </p>
      <Field
        id="transfer-password"
        label="Mật khẩu của bạn *"
        type="password"
        value={password}
        onChange={(event) => setPassword(event.target.value)}
        autoComplete="current-password"
        required
      />
      <div className="form-actions">
        <button type="button" className="btn btn-secondary" onClick={onCancel} disabled={busy}>
          Huỷ
        </button>
        <button type="submit" className="btn btn-danger" disabled={busy}>
          {busy ? "Đang chuyển..." : "Chuyển quyền"}
        </button>
      </div>
    </EditForm>
  );
}

function UsersTab() {
  const { user: me, refreshUser } = useAuth();
  const isTop = me.role === "admin";
  const [filters, setFilters] = useState({ q: "", role: "", class_id: "", page: 1 });
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [classes, setClasses] = useState([]);
  const [editing, setEditing] = useState(null); // null | "new" | người dùng đang sửa
  const [transferTo, setTransferTo] = useState(null); // đồng quản trị viên sắp nhận quyền tối cao
  const { busy, run, notice } = useAction();
  const latestFetch = useRef(0);

  const load = useCallback(async () => {
    const ticket = ++latestFetch.current; // gõ nhanh thì chỉ nhận câu trả lời của lần gõ cuối
    try {
      const result = await api.listUsers(filters);
      if (ticket !== latestFetch.current) return;
      setError("");
      // Vừa xoá người cuối cùng của trang cuối thì lùi về trang còn dữ liệu
      const lastPage = Math.max(1, Math.ceil(result.total / PAGE_SIZE));
      if (filters.page > lastPage) setFilters({ ...filters, page: lastPage });
      else setData(result);
    } catch (err) {
      if (ticket === latestFetch.current) setError(err.message || "Không tải được danh sách.");
    }
  }, [filters]);

  useEffect(() => {
    const timer = setTimeout(load, filters.q ? 250 : 0);
    return () => clearTimeout(timer);
  }, [load, filters.q]);

  const loadClasses = useCallback(() => api.listClassDetails().then(setClasses, () => setClasses([])), []);
  useEffect(() => {
    loadClasses();
  }, [loadClasses]);

  const setFilter = (name) => (event) => setFilters({ ...filters, [name]: event.target.value, page: 1 });

  async function save(body) {
    const isNew = editing === "new";
    const done = await run(
      () => (isNew ? api.createUser(body) : api.updateUser(editing.id, body)),
      isNew ? `Đã thêm tài khoản ${body.username}.` : `Đã lưu tài khoản ${editing.username}.`
    );
    if (done) {
      setEditing(null);
      load();
    }
  }

  async function transfer(password) {
    const done = await run(async () => {
      await api.transferAdmin(transferTo.id, password);
      await refreshUser();
    }, `Đã chuyển quyền tối cao cho ${transferTo.username}. Bạn hiện là đồng quản trị viên.`);
    if (done) {
      setTransferTo(null);
      load();
    }
  }

  function open(item) {
    setTransferTo(null);
    setEditing(item);
  }

  async function act(action, success) {
    if (await run(action, success)) load();
  }

  const pages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;
  const classCode = (id) => classes.find((item) => item.id === id)?.code || `#${id}`;

  return (
    <section className="card admin-section" aria-label="Người dùng">
      {notice}
      <div className="admin-toolbar">
        <Field
          id="filter-q"
          label="Tìm theo tên"
          type="search"
          maxLength={128}
          value={filters.q}
          onChange={setFilter("q")}
        />
        <div className="form-group">
          <label htmlFor="filter-role">Vai trò</label>
          <select id="filter-role" value={filters.role} onChange={setFilter("role")}>
            <option value="">Tất cả</option>
            {Object.entries(ROLE_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </div>
        <div className="form-group">
          <label htmlFor="filter-class">Lớp</label>
          <select id="filter-class" value={filters.class_id} onChange={setFilter("class_id")}>
            <option value="">Tất cả</option>
            {classes.map((item) => (
              <option key={item.id} value={item.id}>
                {item.code}
              </option>
            ))}
          </select>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => open("new")}>
          Thêm người dùng
        </button>
      </div>

      {editing && (
        <UserForm
          key={editing.id ?? "new"}
          initial={editing === "new" ? undefined : editing}
          isSelf={editing.id === me.id}
          canAddAdmin={isTop}
          classes={classes}
          busy={busy}
          onSave={save}
          onCancel={() => setEditing(null)}
        />
      )}
      {transferTo && (
        <TransferForm
          key={transferTo.id}
          target={transferTo}
          busy={busy}
          onSave={transfer}
          onCancel={() => setTransferTo(null)}
        />
      )}
      {error && (
        <LoadError
          message={error}
          onRetry={() => {
            load();
            if (classes.length === 0) loadClasses();
          }}
        />
      )}
      {!data && !error && <p className="muted">Đang tải...</p>}

      {data && (
        <>
          <p className="muted" role="status">
            {data.total} người dùng
          </p>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Tên đăng nhập</th>
                  <th>Họ tên</th>
                  <th>Vai trò</th>
                  <th>Lớp</th>
                  <th>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((item) => (
                  <tr key={item.id}>
                    <td>
                      {item.username} {item.locked && <span className="badge badge-warn">Đã khoá</span>}
                    </td>
                    <td>{item.full_name}</td>
                    <td>{ROLE_LABELS[item.role]}</td>
                    <td>{item.class_ids.map(classCode).join(", ") || "—"}</td>
                    <td>
                      {isTop || item.id === me.id || !isAdmin(item) ? (
                        <div className="admin-actions">
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            disabled={busy}
                            onClick={() => open(item)}
                          >
                            Sửa
                          </button>
                          {item.id !== me.id && (
                            <>
                              {!item.locked && (
                                <button
                                  type="button"
                                  className="btn btn-secondary btn-sm"
                                  disabled={busy}
                                  onClick={() =>
                                    act(
                                      () => api.updateUser(item.id, { locked: true }),
                                      `Đã khoá ${item.username}. Muốn mở khoá thì bấm Sửa và đặt mật khẩu mới.`
                                    )
                                  }
                                >
                                  Khoá
                                </button>
                              )}
                              {isTop && item.role === "co_admin" && !item.locked && (
                                <button
                                  type="button"
                                  className="btn btn-secondary btn-sm"
                                  disabled={busy}
                                  onClick={() => {
                                    setEditing(null);
                                    setTransferTo(item);
                                  }}
                                >
                                  Chuyển quyền
                                </button>
                              )}
                              <DeleteButton
                                label="Xoá"
                                disabled={busy}
                                onDelete={() => {
                                  // Đang mở form của chính người bị xoá thì đóng lại
                                  if (editing?.id === item.id) setEditing(null);
                                  if (transferTo?.id === item.id) setTransferTo(null);
                                  act(() => api.deleteUser(item.id), `Đã xoá ${item.username}.`);
                                }}
                              />
                            </>
                          )}
                        </div>
                      ) : (
                        <span className="muted">Chỉ xem</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {pages > 1 && (
            <div className="admin-actions">
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                disabled={filters.page <= 1}
                onClick={() => setFilters({ ...filters, page: filters.page - 1 })}
              >
                Trang trước
              </button>
              <span>
                Trang {filters.page}/{pages}
              </span>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                disabled={filters.page >= pages}
                onClick={() => setFilters({ ...filters, page: filters.page + 1 })}
              >
                Trang sau
              </button>
            </div>
          )}
        </>
      )}
    </section>
  );
}

// ---------- Lớp và học phần ----------

function ClassForm({ initial, busy, onSave, onCancel }) {
  const [code, setCode] = useState(initial?.code || "");
  const [name, setName] = useState(initial?.name || "");
  return (
    <EditForm
      title={initial ? `Sửa lớp ${initial.code}` : "Thêm lớp"}
      onSubmit={() => onSave({ code: code.trim(), name: name.trim() })}
    >
      <div className="form-grid-2">
        <Field
          id="class-code"
          label="Mã lớp *"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          maxLength={32}
          required
        />
        <Field
          id="class-name"
          label="Tên lớp *"
          value={name}
          onChange={(e) => setName(e.target.value)}
          maxLength={128}
          required
        />
      </div>
      <FormButtons busy={busy} onCancel={onCancel} />
    </EditForm>
  );
}

function CourseForm({ initial, busy, onSave, onCancel }) {
  const [code, setCode] = useState(initial?.code || "");
  const [name, setName] = useState(initial?.name || "");
  // key riêng cho React, vì chương mới chưa có id
  const [chapters, setChapters] = useState(() =>
    (initial?.chapters || []).map((item) => ({ key: item.id, id: item.id, title: item.title }))
  );
  const nextKey = useRef(-1);

  function move(index, step) {
    const list = [...chapters];
    [list[index], list[index + step]] = [list[index + step], list[index]];
    setChapters(list);
  }

  return (
    <EditForm
      title={initial ? `Sửa học phần ${initial.code}` : "Thêm học phần"}
      onSubmit={() =>
        onSave({
          code: code.trim(),
          name: name.trim(),
          chapters: chapters.map((item, index) => ({ id: item.id ?? null, order: index + 1, title: item.title.trim() })),
        })
      }
    >
      <div className="form-grid-2">
        <Field
          id="course-code"
          label="Mã học phần *"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          maxLength={32}
          required
        />
        <Field
          id="course-name"
          label="Tên học phần *"
          value={name}
          onChange={(e) => setName(e.target.value)}
          maxLength={255}
          required
        />
      </div>
      <strong>Các chương</strong>
      <ol className="admin-chapters">
        {chapters.map((item, index) => (
          <li key={item.key}>
            <div className="form-group">
              <input
                type="text"
                aria-label={`Tên chương thứ ${index + 1}`}
                value={item.title}
                maxLength={255}
                required
                onChange={(e) =>
                  setChapters(chapters.map((c) => (c.key === item.key ? { ...c, title: e.target.value } : c)))
                }
              />
            </div>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              aria-label={`Đưa chương thứ ${index + 1} lên`}
              disabled={index === 0}
              onClick={() => move(index, -1)}
            >
              ↑
            </button>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              aria-label={`Đưa chương thứ ${index + 1} xuống`}
              disabled={index === chapters.length - 1}
              onClick={() => move(index, 1)}
            >
              ↓
            </button>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setChapters(chapters.filter((c) => c.key !== item.key))}
            >
              Bỏ
            </button>
          </li>
        ))}
      </ol>
      <div>
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={() => setChapters([...chapters, { key: nextKey.current--, title: "" }])}
        >
          Thêm chương
        </button>
      </div>
      <FormButtons busy={busy} onCancel={onCancel} />
    </EditForm>
  );
}

/** Danh sách mã, tên và một cột riêng; dùng chung cho lớp và học phần vì cách thêm, sửa, xoá như nhau. */
function CatalogTab({ noun, title, fetcher, save, remove, Form, extraTitle, extra, Import }) {
  const { items, reload, status } = useList(fetcher);
  const [editing, setEditing] = useState(null);
  const [importing, setImporting] = useState(null); // lớp đang nhập danh sách
  const { busy, run, notice } = useAction();

  function open(item) {
    setImporting(null);
    setEditing(item);
  }

  async function handleSave(body) {
    const id = editing === "new" ? undefined : editing.id;
    if (await run(() => save(body, id), `Đã lưu ${noun} ${body.code}.`)) {
      setEditing(null);
      reload();
    }
  }

  return (
    <section className="card admin-section" aria-label={title}>
      {notice}
      <div>
        <button type="button" className="btn btn-primary" onClick={() => open("new")}>
          Thêm {noun}
        </button>
      </div>
      {editing && (
        <Form
          key={editing.id ?? "new"}
          initial={editing === "new" ? undefined : editing}
          busy={busy}
          onSave={handleSave}
          onCancel={() => setEditing(null)}
        />
      )}
      {importing && (
        <Import key={importing.id} group={importing} onImported={reload} onClose={() => setImporting(null)} />
      )}
      {status}
      {items && (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Mã</th>
                <th>Tên</th>
                <th>{extraTitle}</th>
                <th>Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id}>
                  <td>{item.code}</td>
                  <td>{item.name}</td>
                  <td>{extra(item)}</td>
                  <td>
                    <div className="admin-actions">
                      {Import && (
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          disabled={busy}
                          onClick={() => {
                            setEditing(null);
                            setImporting(item);
                          }}
                        >
                          Nhập từ Excel
                        </button>
                      )}
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        disabled={busy}
                        onClick={() => open(item)}
                      >
                        Sửa
                      </button>
                      <DeleteButton
                        label="Xoá"
                        disabled={busy}
                        onDelete={async () => {
                          if (editing?.id === item.id) setEditing(null);
                          if (importing?.id === item.id) setImporting(null);
                          if (await run(() => remove(item.id), `Đã xoá ${noun} ${item.code}.`)) reload();
                        }}
                      />
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

const TABS = [
  { id: "users", label: "Người dùng", render: () => <UsersTab /> },
  {
    id: "classes",
    label: "Lớp",
    render: () => (
      <CatalogTab
        key="classes"
        noun="lớp"
        title="Lớp"
        fetcher={api.listClassDetails}
        save={api.saveClass}
        remove={api.deleteClass}
        Form={ClassForm}
        extraTitle="Thành viên"
        extra={(item) => item.member_count}
        Import={RosterImport}
      />
    ),
  },
  {
    id: "courses",
    label: "Học phần",
    render: () => (
      <CatalogTab
        key="courses"
        noun="học phần"
        title="Học phần"
        fetcher={api.listCourses}
        save={api.saveCourse}
        remove={api.deleteCourse}
        Form={CourseForm}
        extraTitle="Số chương"
        extra={(item) => item.chapters.length}
      />
    ),
  },
];

export default function AdminPage() {
  const [tab, setTab] = useState("users");
  return (
    <div className="admin-page">
      <div className="page-header">
        <div>
          <h1>Quản trị</h1>
          <p className="muted">Quản lý tài khoản, lớp và học phần.</p>
        </div>
      </div>
      <div className="study-tabs" role="group" aria-label="Mục quản trị">
        {TABS.map((item) => (
          <button key={item.id} type="button" aria-pressed={tab === item.id} onClick={() => setTab(item.id)}>
            {item.label}
          </button>
        ))}
      </div>
      {TABS.find((item) => item.id === tab).render()}
    </div>
  );
}
