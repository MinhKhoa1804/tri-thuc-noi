import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Máy chủ chưa bật thì Vite trả mã 500 rỗng; đổi thành thông báo cho biết phải làm gì
function explainBackendDown(proxy) {
  proxy.on("error", (_error, _request, response) => {
    if (!response.writeHead || response.headersSent) return;
    response.writeHead(503, { "Content-Type": "application/json; charset=utf-8" });
    response.end(
      JSON.stringify({ detail: "Chưa kết nối được máy chủ. Hãy bật backend ở cổng 8000 rồi thử lại." })
    );
  });
}

// Chạy thử với máy chủ ở cổng khác 8000 (CSDL tạm): đặt biến môi trường API_URL
const API_URL = process.env.API_URL || "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/api": { target: API_URL, configure: explainBackendDown } },
  },
});
