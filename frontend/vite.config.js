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

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/api": { target: "http://127.0.0.1:8000", configure: explainBackendDown } },
  },
});
