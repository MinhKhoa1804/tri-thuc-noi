// Hướng dẫn sử dụng từng bước. Mỗi bước mở đúng trang đang nói tới, để người dùng vừa đọc vừa thấy và thử được.
// Tự hiện một lần cho mỗi tài khoản trên mỗi trình duyệt; mở lại từ menu tài khoản.
import { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { hasRole } from "../AuthContext.jsx";
import { useEscape } from "../escape.js";

const STAFF = ["lecturer", "admin"];

// `roles` bỏ trống là ai cũng thấy; `staffTips` chỉ hiện cho giảng viên và quản trị viên
const STEPS = [
  {
    path: "/",
    title: "Thư viện",
    text: "Nơi chứa giáo trình, bài giảng, slide và đề cương, xếp theo học phần và chương.",
    tips: ["Chọn học phần hoặc chương ở cột Học phần để lọc.", "Bấm Chi tiết để đọc từng trang, Tải để lưu tệp về máy (nếu được cấp quyền)."],
    staffTips: ["Tài liệu bạn tải lên mặc định riêng tư. Nhớ cấp quyền xem trong trang chi tiết."],
  },
  {
    path: "/search",
    title: "Tìm kiếm",
    text: "Tìm một từ hay khái niệm bên trong nội dung mọi tài liệu bạn được xem, không chỉ trong tên tài liệu.",
    tips: ["Gõ không dấu vẫn tìm được, ví dụ “con tro”.", "Kết quả ghi rõ số trang, bấm vào là mở đúng trang đó."],
  },
  {
    path: "/ask",
    title: "Hỏi trợ lý",
    text: "Đặt câu hỏi bằng lời thường, trợ lý trả lời dựa trên học liệu và ghi nguồn.",
    tips: ["Bấm số nguồn [1] để đối chiếu với đoạn gốc.", "Học liệu không có thông tin thì trợ lý nói là không có, không đoán.", "Trợ lý vẫn có thể sai, hãy kiểm tra lại nguồn."],
  },
  {
    path: "/study",
    title: "Ôn tập",
    text: "Mỗi bộ ôn tập có bản tóm tắt, thẻ ghi nhớ và câu trắc nghiệm, rút ra từ chính học liệu.",
    tips: ["Làm trắc nghiệm xong biết ngay đúng sai.", "Mỗi ý đều kèm số trang để xem lại."],
    staffTips: ["Bấm Tạo bộ ôn tập rồi cứ làm việc khác, khi xong sẽ có thông báo. Bạn xem lại rồi mới công bố cho học viên."],
  },
  {
    path: "/review",
    roles: STAFF,
    title: "Xem lại câu hỏi",
    text: "Danh sách câu học viên đã hỏi và câu trả lời của trợ lý.",
    tips: ["Đánh dấu câu trả lời sai và ghi câu trả lời đúng."],
  },
  {
    path: "/stats",
    roles: STAFF,
    title: "Thống kê",
    text: "Cho biết tài liệu nào được dùng nhiều và học viên hay hỏi về chủ đề gì.",
    tips: [
      "Chủ đề được hỏi nhiều thường là chỗ học viên chưa hiểu.",
      "Mục Kết quả ôn tập cho biết ai đã làm trắc nghiệm, mấy điểm. Mục Việc đã giao cho biết ai giao việc gì.",
    ],
  },
  {
    path: "/admin",
    roles: ["admin"],
    title: "Quản trị",
    text: "Quản lý tài khoản, lớp và học phần.",
    tips: ["Mục Lớp nhập được cả danh sách học viên từ tệp Excel.", "Khoá tài khoản thì người đó bị đăng xuất ngay."],
  },
  {
    path: "/notices",
    title: "Thông báo",
    text: "Bấm chuông ở góc trên bên phải để xem việc được giao. Việc có nhãn “Khẩn” cần làm ngay và luôn nằm trên cùng.",
    tips: ["Mở thông báo để đọc yêu cầu, rồi bấm Đã nhận hoặc Đã hoàn thành."],
    staffTips: ["Bấm Soạn thông báo để giao việc. Mục Đã gửi cho biết ai chưa đọc, ai chưa xong."],
  },
  {
    path: "/account",
    title: "Tài khoản của bạn",
    text: "Bấm ảnh đại diện ở góc trên bên phải để sửa hồ sơ, đổi mật khẩu, chọn giao diện sáng hoặc tối, đăng xuất.",
    tips: ["Muốn xem lại hướng dẫn này, chọn Hướng dẫn sử dụng trong menu đó."],
  },
];

const keyOf = (user) => `ttn_guide_done_${user.id}`;

export function guideDone(user) {
  try {
    return localStorage.getItem(keyOf(user)) !== null;
  } catch {
    return true; // không nhớ được thì đừng tự hiện mỗi lần mở trang
  }
}

export default function Guide({ user, onClose }) {
  const navigate = useNavigate();
  const location = useLocation();
  const startedAt = useRef(`${location.pathname}${location.search}`);
  const nextRef = useRef(null);
  const [index, setIndex] = useState(0);
  const steps = STEPS.filter((step) => !step.roles || hasRole(user, step.roles));
  const step = steps[index];
  const last = index === steps.length - 1;
  const tips = [...step.tips, ...(step.staffTips && hasRole(user, STAFF) ? step.staffTips : [])];

  useEffect(() => {
    navigate(step.path, { replace: true });
    nextRef.current.focus({ preventScroll: true });
    // Chỉ chuyển trang khi sang bước khác; người dùng tự bấm sang trang khác giữa chừng thì để yên
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [step.path]);

  function finish() {
    try {
      localStorage.setItem(keyOf(user), "1");
    } catch {
      // xem guideDone
    }
    // Về trang lúc mở hướng dẫn. Người dùng đã tự sang trang khác giữa chừng thì ở lại trang đó
    if (`${location.pathname}${location.search}` === step.path) navigate(startedAt.current, { replace: true });
    onClose();
  }

  useEscape(true, finish); // như nút Bỏ qua

  // Ô nhập của trang Hỏi trợ lý nằm ở cuối màn hình, nên ở đó khung hướng dẫn chuyển lên trên
  const place = location.pathname === "/ask" ? "guide-top" : "";

  return (
    <section className={`card guide ${place}`} role="dialog" aria-labelledby="guide-title" aria-describedby="guide-text">
      <div className="guide-head">
        <span className="muted">
          Hướng dẫn · {index + 1}/{steps.length}
        </span>
        {!last && (
          <button type="button" className="guide-skip" onClick={finish}>
            Bỏ qua
          </button>
        )}
      </div>
      <progress className="guide-progress" value={index + 1} max={steps.length} aria-hidden="true" />
      <div className="guide-body" aria-live="polite">
        <h2 id="guide-title">{step.title}</h2>
        <p id="guide-text">{step.text}</p>
        <ul>
          {tips.map((tip) => (
            <li key={tip}>{tip}</li>
          ))}
        </ul>
      </div>
      <div className="form-actions">
        {index > 0 && (
          <button type="button" className="btn btn-secondary" onClick={() => setIndex(index - 1)}>
            Quay lại
          </button>
        )}
        <button ref={nextRef} type="button" className="btn btn-primary" onClick={last ? finish : () => setIndex(index + 1)}>
          {last ? "Kết thúc" : "Đã rõ"}
        </button>
      </div>
    </section>
  );
}
