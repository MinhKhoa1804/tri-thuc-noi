// Định tuyến chính của ứng dụng. Các trang AG-02..AG-06 sẽ thay thế Placeholder tương ứng.
import { Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, ProtectedRoute } from "./AuthContext.jsx";
import AskPage from "./pages/AskPage.jsx";
import Layout from "./components/Layout.jsx";
import LibraryDetailPage from "./pages/LibraryDetailPage.jsx";
import LibraryPage from "./pages/LibraryPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import ReviewPage from "./pages/ReviewPage.jsx";
import SearchPage from "./pages/SearchPage.jsx";
import StatsPage from "./pages/StatsPage.jsx";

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
          <Route path="/ask" element={<AskPage />} />
          <Route
            path="/review"
            element={
              <ProtectedRoute roles={["lecturer", "admin"]}>
                <ReviewPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/stats"
            element={
              <ProtectedRoute roles={["lecturer", "admin"]}>
                <StatsPage />
              </ProtectedRoute>
            }
          />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AuthProvider>
  );
}
