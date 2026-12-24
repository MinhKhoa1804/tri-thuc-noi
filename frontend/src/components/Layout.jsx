// Bố cục chung: thanh điều hướng, ẩn mục theo vai trò, hỗ trợ thu gọn trên điện thoại.
import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { ROLE_LABELS, useAuth } from "../AuthContext.jsx";
import { USE_MOCK } from "../api.js";

const NAV_ITEMS = [
  { to: "/", label: "Thư viện", end: true },
  { to: "/search", label: "Tìm kiếm" },
  { to: "/ask", label: "Hỏi trợ lý" },
  { to: "/study", label: "Ôn tập" },
  { to: "/review", label: "Xem lại câu hỏi", roles: ["lecturer", "admin"] },
  { to: "/stats", label: "Thống kê", roles: ["lecturer", "admin"] },
  { to: "/admin", label: "Quản trị", roles: ["admin"] },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);

  const visibleItems = NAV_ITEMS.filter(
    (item) => !item.roles || (user && item.roles.includes(user.role))
  );

  function handleLogout() {
    setMenuOpen(false);
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand-group">
            <NavLink to="/" className="brand" onClick={() => setMenuOpen(false)}>
              <img
                src="/logo.webp"
                alt="Logo Tri Thức Nội"
                className="brand-logo"
              />
              <span>Tri Thức Nội</span>
            </NavLink>
            {USE_MOCK && <span className="badge badge-warn">Chế độ mock</span>}
          </div>

          <button
            type="button"
            className="menu-toggle"
            aria-label="Mở hoặc đóng menu điều hướng"
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((prev) => !prev)}
          >
            {menuOpen ? "Đóng ✕" : "Menu ☰"}
          </button>

          <nav className={`nav-links ${menuOpen ? "open" : ""}`} aria-label="Điều hướng chính">
            <div className="nav-items">
              {visibleItems.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  onClick={() => setMenuOpen(false)}
                  className={({ isActive }) =>
                    isActive ? "nav-link active" : "nav-link"
                  }
                >
                  {item.label}
                </NavLink>
              ))}
            </div>

            {user && (
              <div className="user-bar">
                <div className="user-info">
                  <span className="user-name">{user.full_name}</span>
                  <span className="user-role">
                    {ROLE_LABELS[user.role] || user.role}
                  </span>
                </div>
                <NavLink to="/account" className="btn btn-secondary btn-sm" onClick={() => setMenuOpen(false)}>
                  Đổi mật khẩu
                </NavLink>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={handleLogout}
                >
                  Đăng xuất
                </button>
              </div>
            )}
          </nav>
        </div>
      </header>

      <main className="main-content">
        <Outlet />
      </main>
    </div>
  );
}
