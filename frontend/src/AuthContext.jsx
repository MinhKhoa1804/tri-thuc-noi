// Ngữ cảnh xác thực người dùng và component bảo vệ tuyến đường theo vai trò.
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { Link, Navigate, useLocation } from "react-router-dom";
import * as api from "./api.js";

const AuthContext = createContext(null);

export const ROLE_LABELS = {
  admin: "Quản trị viên",
  lecturer: "Giảng viên",
  student: "Học viên",
};

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function hydrateSession() {
      if (!api.getToken()) {
        if (active) setLoading(false);
        return;
      }
      try {
        const profile = await api.me();
        if (active) setUser(profile);
      } catch {
        api.clearToken();
        if (active) setUser(null);
      } finally {
        if (active) setLoading(false);
      }
    }

    hydrateSession();
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(async (username, password) => {
    await api.login(username, password);
    const profile = await api.me();
    setUser(profile);
    return profile;
  }, []);

  const logout = useCallback(() => {
    api.logout();
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth phải được gọi bên trong AuthProvider.");
  }
  return ctx;
}

export function ProtectedRoute({ roles, children }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="state-card">
        <p>Đang kiểm tra phiên đăng nhập...</p>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }

  if (roles && !roles.includes(user.role)) {
    return (
      <div className="card state-card">
        <h2>Không có quyền truy cập</h2>
        <p className="muted">
          Trang này chỉ dành cho vai trò giảng viên hoặc quản trị viên. Tài khoản
          hiện tại của bạn là <strong>{ROLE_LABELS[user.role] || user.role}</strong>.
        </p>
        <Link className="btn btn-primary" to="/">
          Về trang Thư viện
        </Link>
      </div>
    );
  }

  return children;
}
