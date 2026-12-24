// Dữ liệu giả: 3 học phần kèm chương theo đúng docs/API_CONTRACT.md.
export const MOCK_COURSES = [
  {
    id: 1,
    code: "KTLT",
    name: "Kỹ thuật lập trình",
    chapters: [
      { id: 1, order: 1, title: "Chương 1. Tổng quan về lập trình" },
      { id: 2, order: 2, title: "Chương 2. Hàm và đệ quy" },
      { id: 3, order: 3, title: "Chương 3. Con trỏ và mảng động" },
      { id: 4, order: 4, title: "Chương 4. Thuật toán sắp xếp và tìm kiếm" },
    ],
  },
  {
    id: 2,
    code: "CTDL",
    name: "Cấu trúc dữ liệu và giải thuật",
    chapters: [
      { id: 5, order: 1, title: "Chương 1. Đánh giá độ phức tạp" },
      { id: 6, order: 2, title: "Chương 2. Danh sách liên kết, ngăn xếp, hàng đợi" },
      { id: 7, order: 3, title: "Chương 3. Cây và đồ thị cơ bản" },
    ],
  },
  {
    id: 3,
    code: "CSDL",
    name: "Cơ sở dữ liệu",
    chapters: [
      { id: 8, order: 1, title: "Chương 1. Mô hình thực thể - liên kết" },
      { id: 9, order: 2, title: "Chương 2. Đại số quan hệ và SQL" },
      { id: 10, order: 3, title: "Chương 3. Chuẩn hóa dữ liệu" },
    ],
  },
];
