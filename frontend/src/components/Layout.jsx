// Bố cục chung: thanh điều hướng, ẩn mục theo vai trò, hỗ trợ thu gọn trên điện thoại.
import { useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { hasRole, useAuth } from "../AuthContext.jsx";
import { USE_MOCK } from "../api.js";
import Guide, { guideDone } from "./Guide.jsx";
import NoticeBell from "./NoticeBell.jsx";
import StudyNotifier from "./StudyNotifier.jsx";
import UserMenu from "./UserMenu.jsx";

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
  const { user } = useAuth();
  const { pathname } = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);
  // Lần đầu dùng thì tự mở hướng dẫn, nhưng không chen vào khi người dùng vào thẳng một trang bằng đường dẫn
  const [guideOpen, setGuideOpen] = useState(() => pathname === "/" && !guideDone(user));

  const visibleItems = NAV_ITEMS.filter(
    (item) => !item.roles || hasRole(user, item.roles)
  );

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand-group">
            <NavLink to="/" className="brand" onClick={() => setMenuOpen(false)}>
              <img
                src="/hoc-vien.svg"
                alt="Học viện Kỹ thuật và Công nghệ An ninh"
                title="Học viện Kỹ thuật và Công nghệ An ninh"
                className="school-logo"
              />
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
            <span className="menu-word">{menuOpen ? "Đóng" : "Menu"}</span> {menuOpen ? "✕" : "☰"}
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
          </nav>

          <NoticeBell onOpen={() => setMenuOpen(false)} />
          <UserMenu onOpen={() => setMenuOpen(false)} onGuide={() => setGuideOpen(true)} />
        </div>
      </header>

      <main className="main-content">
        <Outlet />
      </main>

      <StudyNotifier userId={user.id} />
      {guideOpen && <Guide user={user} onClose={() => setGuideOpen(false)} />}
    </div>
  );
}
