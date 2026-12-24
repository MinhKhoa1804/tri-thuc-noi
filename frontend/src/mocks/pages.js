// Dữ liệu giả cho nội dung trang đọc (Reader) và trạng thái xử lý/OCR theo contract v0.4.

export const MOCK_VERSION_STATUS_META = {
  101: { status: "ready", pages: 40, ocr_pages: 4, error: null },
  100: { status: "ready", pages: 36, ocr_pages: 0, error: null },
  102: { status: "ready", pages: 12, ocr_pages: 0, error: null },
  103: { status: "ready", pages: 18, ocr_pages: 0, error: null },
  104: { status: "ready", pages: 8, ocr_pages: 0, error: null },
  99: { status: "ready", pages: 7, ocr_pages: 0, error: null },
  98: { status: "ready", pages: 6, ocr_pages: 0, error: null },
  105: { status: "ready", pages: 20, ocr_pages: 2, error: null },
  106: { status: "processing", pages: 0, ocr_pages: 0, error: null },
  107: { status: "ready", pages: 30, ocr_pages: 0, error: null },
  97: { status: "ready", pages: 28, ocr_pages: 0, error: null },
  108: { status: "pending", pages: 0, ocr_pages: 0, error: null },
  96: {
    status: "failed",
    pages: 0,
    ocr_pages: 0,
    error: "Không đọc được cấu trúc tệp PPTX (tệp có thể bị lỗi hoặc đặt mật khẩu bảo vệ).",
  },
};

// Các trang có nội dung đặc thù khớp SearchHit và Citation mẫu (có cả văn bản chứa ký tự < > và OCR).
export const MOCK_SPECIAL_PAGES = {
  "101:1": {
    from_ocr: false,
    text:
      "GIÁO TRÌNH KỸ THUẬT LẬP TRÌNH CƠ BẢN\n\n" +
      "Chương 1. Tổng quan về lập trình\n" +
      "Ví dụ chương trình C đầu tiên luôn bắt đầu bằng khai báo thư viện:\n" +
      "#include <stdio.h>\n" +
      "int main() {\n" +
      "    printf(\"Xin chào Tri Thức Nội!\\n\");\n" +
      "    return 0;\n" +
      "}\n\n" +
      "Ghi chú: Ký tự <stdio.h> phải hiển thị nguyên văn, không bị trình duyệt hiểu là thẻ HTML.",
  },
  "101:2": {
    from_ocr: true,
    text:
      "Bản quét bảng so sánh các kiểu dữ liệu cơ bản:\n\n" +
      "- int: số nguyên 32-bit\n" +
      "- double: số thực dấu phẩy động 64-bit\n" +
      "- char: ký tự đơn 8-bit\n\n" +
      "Trang này được nhận dạng tự động từ ảnh scan bằng OCR tiếng Việt.",
  },
  "101:37": {
    from_ocr: false,
    text:
      "Chương 4. Thuật toán sắp xếp và tìm kiếm\n\n" +
      "4.3. Sắp xếp nhanh (Quicksort)\n" +
      "Thuật toán sắp xếp nhanh chọn một phần tử chốt (pivot) và phân hoạch mảng thành hai phần:\n" +
      "các phần tử nhỏ hơn hoặc bằng pivot ở bên trái, lớn hơn pivot ở bên phải.\n\n" +
      "Độ phức tạp trung bình của sắp xếp nhanh là O(n log n), còn trường hợp xấu nhất là O(n²).\n" +
      "Trường hợp xấu nhất xảy ra khi mảng gần như đã sắp xếp và luôn chọn phần tử đầu/cuối làm chốt.",
  },
  "102:8": {
    from_ocr: false,
    text:
      "Bài giảng: Hàm và đệ quy\n\n" +
      "Nguyên tắc thiết kế hàm đệ quy:\n" +
      "1. Mỗi hàm đệ quy phải có điều kiện dừng rõ ràng để tránh tràn ngăn xếp lời gọi.\n" +
      "2. Mỗi bước gọi đệ quy phải thu nhỏ bài toán tiến dần về điều kiện dừng.\n\n" +
      "Ví dụ: Tính giai thừa n! với điều kiện dừng n <= 1 trả về 1.",
  },
  "103:12": {
    from_ocr: false,
    text:
      "Slide 12: Sắp xếp nhanh (Quicksort)\n\n" +
      "• Quicksort chia mảng quanh phần tử chốt (pivot) và đệ quy trên hai nửa mảng con.\n" +
      "• Phân hoạch tại chỗ (in-place) giúp tiết kiệm bộ nhớ phụ O(log n) cho ngăn xếp đệ quy.\n" +
      "• Với dữ liệu ngẫu nhiên, Quicksort thường nhanh hơn Mergesort trong thực tế.",
  },
  "105:15": {
    from_ocr: false,
    text:
      "Chương 2. Ngăn xếp (Stack)\n\n" +
      "Ngăn xếp hoạt động theo nguyên lý LIFO (vào sau ra trước) với hai thao tác push và pop.\n" +
      "• push(x): thêm phần tử x vào đỉnh ngăn xếp — độ phức tạp O(1).\n" +
      "• pop(): lấy và xoá phần tử ở đỉnh ngăn xếp — độ phức tạp O(1).\n" +
      "• top()/peek(): xem phần tử đỉnh mà không xoá — độ phức tạp O(1).",
  },
  "106:1": {
    from_ocr: true,
    text:
      "Slide Cây nhị phân tìm kiếm (BST) — bản scan\n\n" +
      "Mỗi nút trong cây nhị phân tìm kiếm thoả mãn:\n" +
      "• Mọi khoá ở cây con trái nhỏ hơn khoá tại nút hiện tại.\n" +
      "• Mọi khoá ở cây con phải lớn hơn khoá tại nút hiện tại.",
  },
  "107:24": {
    from_ocr: false,
    text:
      "Chương 2. Đại số quan hệ và SQL\n\n" +
      "Phép kết nối (JOIN):\n" +
      "Câu lệnh JOIN kết hợp dữ liệu giữa hai bảng dựa trên khóa ngoại tương ứng.\n\n" +
      "Ví dụ:\n" +
      "SELECT sv.ho_ten, l.ten_lop\n" +
      "FROM sinh_vien sv\n" +
      "INNER JOIN lop_hoc l ON sv.lop_id = l.id;",
  },
};

export function buildMockPageText(documentTitle, versionNo, pageNo, totalPages) {
  return (
    `${documentTitle} (phiên bản v${versionNo})\n` +
    `Trang ${pageNo} / ${totalPages}\n\n` +
    `Đây là nội dung văn bản giả lập của trang ${pageNo}.\n` +
    "Khi kết nối backend thật, nội dung này được đọc trực tiếp từ bảng page_texts của mô-đun ingest."
  );
}
