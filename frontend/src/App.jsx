// Định tuyến chính của ứng dụng. Các trang AG-02..AG-06 sẽ thay thế Placeholder tương ứng.
import { Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, ProtectedRoute } from "./AuthContext.jsx";
import Layout from "./components/Layout.jsx";
import LibraryDetailPage from "./pages/LibraryDetailPage.jsx";
import LibraryPage from "./pages/LibraryPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import SearchPage from "./pages/SearchPage.jsx";

function Placeholder({ title, description, taskCode }) {
  return (
    <section className="card placeholder-card">
      <div className="placeholder-header">
        <h2>{title}</h2>
        <span className="badge">{taskCode}</span>
      </div>
      <p className="muted">{description}</p>
    </section>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<LoginPage />} />

        <Route
          element={
            <ProtectedRoute>
              <Layout />
            </ProtectedRoute>
          }
        >
          <Route path="/" element={<LibraryPage />} />
          <Route path="/documents/:id" element={<LibraryDetailPage />} />
          <Route path="/search" element={<SearchPage />} />
          <Route
            path="/ask"
            element={
              <Placeholder
                title="Trợ lý hỏi đáp"
                taskCode="AG-04"
                description="Giao diện chat kèm trích dẫn nguồn bấm được sẽ được xây dựng ở AG-04."
              />
            }
          />
          <Route
            path="/review"
            element={
              <ProtectedRoute roles={["lecturer", "admin"]}>
                <Placeholder
                  title="Giảng viên xem lại câu hỏi"
                  taskCode="AG-06"
                  description="Bảng nhật ký QaLog, bộ lọc và chức năng đánh dấu/chỉnh sửa câu trả lời sẽ được xây dựng ở AG-06."
                />
              </ProtectedRoute>
            }
          />
          <Route
            path="/stats"
            element={
              <ProtectedRoute roles={["lecturer", "admin"]}>
                <Placeholder
                  title="Thống kê"
                  taskCode="AG-06"
                  description="Biểu đồ lượt truy cập, top tài liệu và top chủ đề sẽ được xây dựng ở AG-06."
                />
              </ProtectedRoute>
            }
          />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AuthProvider>
  );
}
