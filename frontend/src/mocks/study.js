// Dữ liệu giả: một bộ ôn tập đã công bố, theo docs/API_CONTRACT.md.
const CARDS = [
  { id: 1, page_no: 1, term: "Danh sách liên kết", description: "Dãy các nút, mỗi nút giữ dữ liệu và địa chỉ của nút kế tiếp" },
  { id: 2, page_no: 2, term: "Ngăn xếp", description: "Cấu trúc dữ liệu lấy phần tử theo nguyên lý vào sau ra trước" },
  { id: 3, page_no: 3, term: "Hàng đợi", description: "Cấu trúc dữ liệu phục vụ theo nguyên lý vào trước ra trước" },
  { id: 4, page_no: 4, term: "Con trỏ", description: "Biến lưu địa chỉ của một ô nhớ khác" },
  { id: 5, page_no: 5, term: "Cấp phát động", description: "Xin thêm bộ nhớ trong lúc chương trình đang chạy" },
  { id: 6, page_no: 6, term: "Rò rỉ bộ nhớ", description: "Vùng nhớ đã xin nhưng không được trả lại sau khi dùng xong" },
];

const SUMMARY = [
  { page_no: 1, heading: "Danh sách liên kết", text: "Danh sách liên kết là dãy các nút, mỗi nút giữ dữ liệu và địa chỉ của nút kế tiếp." },
  { page_no: 2, heading: "Ngăn xếp và hàng đợi", text: "Ngăn xếp lấy phần tử theo nguyên lý vào sau ra trước." },
  { page_no: 3, heading: "Ngăn xếp và hàng đợi", text: "Hàng đợi phục vụ theo nguyên lý vào trước ra trước." },
  { page_no: 4, heading: "Con trỏ và bộ nhớ động", text: "Con trỏ là biến lưu địa chỉ của một ô nhớ khác." },
  { page_no: 6, heading: "Con trỏ và bộ nhớ động", text: "Vùng nhớ đã xin mà không trả lại sau khi dùng xong sẽ gây rò rỉ bộ nhớ." },
].map((point, index) => ({ id: index + 1, ...point }));

const QUIZ = CARDS.map((card, i) => {
  const correct = i % 4;
  const others = [1, 2, 3].map((step) => CARDS[(i + step) % CARDS.length]);
  const choices = [...others.slice(0, correct), card, ...others.slice(correct)];
  const asksDescription = i % 2 === 0;
  return {
    card_id: card.id,
    page_no: card.page_no,
    text: asksDescription
      ? `Phát biểu nào đúng về “${card.term}”?`
      : `Khái niệm nào được mô tả như sau: “${card.description}”?`,
    options: choices.map((c) => (asksDescription ? c.description : c.term)),
    correct,
  };
});

export const MOCK_STUDY_SETS = [
  {
    id: 1,
    title: "Danh sách liên kết và ngăn xếp",
    version_id: 105,
    page_from: 1,
    page_to: 6,
    target: 6,
    status: "ready",
    error: null,
    published: true,
    created_at: "2026-12-20T02:00:00Z",
    summary: SUMMARY,
    cards: CARDS,
    quiz: QUIZ,
  },
];

export const MOCK_STUDY_PROGRESS = [
  {
    id: 1,
    title: "Danh sách liên kết và ngăn xếp",
    document_title: "Cấu trúc dữ liệu",
    creator: "Giảng viên Nguyễn A",
    created_at: "2026-12-20T02:00:00Z",
    published: true,
    students: 2,
    done: 1,
    average: 0.8,
  },
];

const student = (username, full_name, result) => ({
  username,
  full_name,
  classes: ["KTLT-01"],
  attempts: 0,
  best_correct: null,
  best_total: null,
  last_at: null,
  ...result,
});

export const MOCK_STUDENT_PROGRESS = [
  student("hv02", "Học viên Lê C"),
  student("hv01", "Học viên Trần B", { attempts: 2, best_correct: 4, best_total: 5, last_at: "2026-12-22T03:00:00Z" }),
];
