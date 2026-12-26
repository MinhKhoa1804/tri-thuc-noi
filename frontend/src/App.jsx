// Định tuyến chính của ứng dụng.
import { Suspense, lazy } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { AskProvider } from "./AskContext.jsx";
import { AuthProvider, ProtectedRoute } from "./AuthContext.jsx";
import AdminPage from "./pages/AdminPage.jsx";
import AskPage from "./pages/AskPage.jsx";
import Layout from "./components/Layout.jsx";
import LibraryDetailPage from "./pages/LibraryDetailPage.jsx";
import LibraryPage from "./pages/LibraryPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import NoticesPage from "./pages/NoticesPage.jsx";
import PasswordPage from "./pages/PasswordPage.jsx";
import ProfilePage from "./pages/ProfilePage.jsx";
import ReaderPage from "./pages/ReaderPage.jsx";
import ReviewPage from "./pages/ReviewPage.jsx";
import SearchPage from "./pages/SearchPage.jsx";
import StudyPage from "./pages/StudyPage.jsx";
import StudySetPage from "./pages/StudySetPage.jsx";

// Thư viện biểu đồ nặng hơn phần còn lại của ứng dụng, nên chỉ tải khi mở trang Thống kê.
const StatsPage = lazy(() => import("./pages/StatsPage.jsx"));

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<LoginPage />} />

        <Route
          element={
            <ProtectedRoute>
              <AskProvider>
                <Layout />
              </AskProvider>
            </ProtectedRoute>
          }
        >
          <Route path="/" element={<LibraryPage />} />
          <Route path="/documents/:id" element={<LibraryDetailPage />} />
          <Route path="/read/:versionId/:pageNo" element={<ReaderPage />} />
          <Route path="/search" element={<SearchPage />} />
          <Route path="/ask" element={<AskPage />} />
          <Route path="/study" element={<StudyPage />} />
          <Route path="/study/:id" element={<StudySetPage />} />
          <Route path="/notices" element={<NoticesPage />} />
          <Route path="/account" element={<ProfilePage />} />
          <Route path="/account/password" element={<PasswordPage />} />
          <Route
            path="/admin"
            element={
              <ProtectedRoute roles={["admin"]}>
                <AdminPage />
              </ProtectedRoute>
            }
          />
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
                <Suspense fallback={<p className="muted">Đang tải trang thống kê...</p>}>
                  <StatsPage />
                </Suspense>
              </ProtectedRoute>
            }
          />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AuthProvider>
  );
}
