// Dữ liệu giả cho tìm kiếm, hỏi đáp và nhật ký QaLog.
export const MOCK_SEARCH_HITS = [
  {
    version_id: 103,
    course_id: 1,
    document_title: "Slide Sắp xếp nhanh và sắp xếp trộn",
    page_no: 12,
    score: 8.45,
    snippet: "... thuật toán <mark>sắp xếp nhanh</mark> (Quicksort) chọn phần tử chốt và phân hoạch mảng tại chỗ ...",
  },
  {
    version_id: 101,
    course_id: 1,
    document_title: "Giáo trình Kỹ thuật lập trình cơ bản",
    page_no: 37,
    score: 7.82,
    snippet: "... độ phức tạp trung bình của <mark>sắp xếp nhanh</mark> là O(n log n), trường hợp xấu nhất O(n²) ...",
  },
  {
    version_id: 102,
    course_id: 1,
    document_title: "Bài giảng Hàm và đệ quy",
    page_no: 8,
    score: 6.14,
    snippet: "... mỗi hàm <mark>đệ quy</mark> phải có điều kiện dừng rõ ràng để tránh tràn ngăn xếp lời gọi ...",
  },
  {
    version_id: 105,
    course_id: 2,
    document_title: "Bài giảng Danh sách liên kết và Ngăn xếp",
    page_no: 15,
    score: 6.91,
    snippet: "... <mark>ngăn xếp</mark> hoạt động theo nguyên lý LIFO (vào sau ra trước) với hai thao tác push và pop ...",
  },
  {
    version_id: 107,
    course_id: 3,
    document_title: "Giáo trình Đại số quan hệ và SQL",
    page_no: 24,
    score: 7.36,
    snippet: "... câu lệnh <mark>JOIN</mark> kết hợp dữ liệu giữa hai bảng dựa trên khóa ngoại tương ứng ...",
  },
];

export const MOCK_ANSWERS = [
  {
    course_id: 1,
    keywords: ["quicksort", "sắp xếp nhanh", "sap xep nhanh"],
    question: "Quicksort có độ phức tạp bao nhiêu?",
    text: "Sắp xếp nhanh (Quicksort) có độ phức tạp thời gian trung bình là O(n log n) và trường hợp xấu nhất là O(n²) khi phần tử chốt luôn rơi vào giá trị cực biên. Thuật toán chia mảng quanh phần tử chốt rồi đệ quy trên hai nửa mảng con [1][2].",
    found: true,
    citations: [
      {
        version_id: 101,
        document_title: "Giáo trình Kỹ thuật lập trình cơ bản",
        page_no: 37,
        quote: "Độ phức tạp trung bình của sắp xếp nhanh là O(n log n), còn trường hợp xấu nhất là O(n²).",
      },
      {
        version_id: 103,
        document_title: "Slide Sắp xếp nhanh và sắp xếp trộn",
        page_no: 12,
        quote: "Quicksort chia mảng quanh phần tử chốt (pivot) và đệ quy trên hai nửa mảng con.",
      },
    ],
  },
  {
    course_id: 2,
    keywords: ["ngăn xếp", "ngan xep", "stack", "lifo"],
    question: "Ngăn xếp hoạt động theo nguyên lý nào?",
    text: "Ngăn xếp (Stack) hoạt động theo nguyên lý LIFO (Last In, First Out — vào sau ra trước), hỗ trợ thêm phần tử ở đỉnh (push) và lấy phần tử ở đỉnh (pop) [1].",
    found: true,
    citations: [
      {
        version_id: 105,
        document_title: "Bài giảng Danh sách liên kết và Ngăn xếp",
        page_no: 15,
        quote: "Ngăn xếp hoạt động theo nguyên lý LIFO (vào sau ra trước) với hai thao tác push và pop.",
      },
    ],
  },
  {
    course_id: 3,
    keywords: ["join", "sql", "liên kết bảng"],
    question: "Câu lệnh JOIN trong SQL dùng để làm gì?",
    text: "JOIN dùng để kết hợp các bản ghi từ hai hoặc nhiều bảng dựa trên điều kiện liên kết giữa các cột (thường là khóa chính và khóa ngoại) [1].",
    found: true,
    citations: [
      {
        version_id: 107,
        document_title: "Giáo trình Đại số quan hệ và SQL",
        page_no: 24,
        quote: "Câu lệnh JOIN kết hợp dữ liệu giữa hai bảng dựa trên khóa ngoại tương ứng.",
      },
    ],
  },
];

export const MOCK_NOT_FOUND_ANSWER = {
  text: "Chưa tìm thấy thông tin phù hợp trong học liệu hiện có của học phần này để trả lời chính xác câu hỏi của bạn.",
  found: false,
  citations: [],
};

export const MOCK_QA_LOGS = [
  {
    id: 1,
    user_full_name: "Học viên Trần B",
    course_id: 1,
    question: "Quicksort có độ phức tạp bao nhiêu?",
    answer: "Trung bình O(n log n), xấu nhất O(n²) [1].",
    found: true,
    citations: [
      {
        version_id: 101,
        document_title: "Giáo trình Kỹ thuật lập trình cơ bản",
        page_no: 37,
        quote: "Độ phức tạp trung bình của sắp xếp nhanh là O(n log n), còn trường hợp xấu nhất là O(n²).",
      },
    ],
    flagged_wrong: false,
    flag_note: null,
    corrected_answer: null,
    created_at: "2026-12-23T09:15:00",
  },
  {
    id: 2,
    user_full_name: "Học viên Phạm E",
    course_id: 2,
    question: "Độ phức tạp thao tác push của ngăn xếp là gì?",
    answer: "Thao tác push mất O(n) thời gian.",
    found: true,
    citations: [
      {
        version_id: 105,
        document_title: "Bài giảng Danh sách liên kết và Ngăn xếp",
        page_no: 15,
        quote: "Ngăn xếp hoạt động theo nguyên lý LIFO...",
      },
    ],
    flagged_wrong: true,
    flag_note: "Mô hình nhầm độ phức tạp thao tác thêm phần tử vào đỉnh ngăn xếp.",
    corrected_answer: "Thao tác push và pop ở đỉnh ngăn xếp đều có độ phức tạp O(1).",
    created_at: "2026-12-23T14:30:00",
  },
  {
    id: 3,
    user_full_name: "Học viên Vũ F",
    course_id: 3,
    question: "Môn học này có thi thực hành cuối kỳ không?",
    answer: "Chưa tìm thấy thông tin phù hợp trong học liệu hiện có.",
    found: false,
    citations: [],
    flagged_wrong: false,
    flag_note: null,
    corrected_answer: null,
    created_at: "2026-12-24T07:45:00",
  },
];
