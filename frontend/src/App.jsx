// Khung điều hướng. Các trang trong src/pages/ do Antigravity dựng theo docs/TASKS.md.
import { Link, Route, Routes } from "react-router-dom";

function Placeholder({ title }) {
  return <h2>{title} — đang xây dựng</h2>;
}

export default function App() {
  return (
    <div>
      <nav style={{ display: "flex", gap: 16, padding: 12, borderBottom: "1px solid #ddd" }}>
        <Link to="/">Thư viện</Link>
        <Link to="/search">Tìm kiếm</Link>
        <Link to="/ask">Hỏi trợ lý</Link>
        <Link to="/review">Xem lại câu hỏi</Link>
        <Link to="/stats">Thống kê</Link>
      </nav>
      <main style={{ padding: 16 }}>
        <Routes>
          <Route path="/" element={<Placeholder title="Thư viện học liệu" />} />
          <Route path="/login" element={<Placeholder title="Đăng nhập" />} />
          <Route path="/search" element={<Placeholder title="Tìm kiếm toàn văn" />} />
          <Route path="/ask" element={<Placeholder title="Trợ lý hỏi đáp" />} />
          <Route path="/review" element={<Placeholder title="Giảng viên xem lại câu hỏi" />} />
          <Route path="/stats" element={<Placeholder title="Thống kê" />} />
        </Routes>
      </main>
    </div>
  );
}
