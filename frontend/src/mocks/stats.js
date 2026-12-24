// Dữ liệu giả cho các endpoint thống kê.
export const MOCK_STATS_OVERVIEW = {
  visits_by_day: [
    { date: "2026-12-18", count: 24 },
    { date: "2026-12-19", count: 31 },
    { date: "2026-12-20", count: 19 },
    { date: "2026-12-21", count: 28 },
    { date: "2026-12-22", count: 42 },
    { date: "2026-12-23", count: 37 },
    { date: "2026-12-24", count: 15 },
  ],
  documents: 8,
  questions: 54,
  unanswered_rate: 0.13,
};

export const MOCK_TOP_DOCUMENTS = [
  { document_id: 1, title: "Giáo trình Kỹ thuật lập trình cơ bản", views: 128, downloads: 64 },
  { document_id: 3, title: "Slide Sắp xếp nhanh và sắp xếp trộn", views: 96, downloads: 51 },
  { document_id: 7, title: "Giáo trình Đại số quan hệ và SQL", views: 88, downloads: 40 },
  { document_id: 5, title: "Bài giảng Danh sách liên kết và Ngăn xếp", views: 74, downloads: 0 },
  { document_id: 4, title: "Đề cương học phần Cấu trúc dữ liệu", views: 62, downloads: 35 },
];

export const MOCK_TOP_TOPICS = [
  {
    topic: "Thuật toán sắp xếp",
    count: 18,
    course_id: 1,
    sample_questions: [
      "Quicksort có độ phức tạp bao nhiêu?",
      "Khi nào nên dùng Mergesort thay vì Quicksort?",
    ],
  },
  {
    topic: "Ngăn xếp và hàng đợi",
    count: 14,
    course_id: 2,
    sample_questions: [
      "Ngăn xếp khác hàng đợi ở điểm nào?",
      "Độ phức tạp của push và pop là bao nhiêu?",
    ],
  },
  {
    topic: "Truy vấn SQL",
    count: 11,
    course_id: 3,
    sample_questions: [
      "Câu lệnh JOIN trong SQL dùng để làm gì?",
      "Phân biệt WHERE và HAVING?",
    ],
  },
];
