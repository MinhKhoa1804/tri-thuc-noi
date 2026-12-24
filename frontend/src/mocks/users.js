// Dữ liệu giả cho người dùng — toàn bộ thông tin là giả lập.
export const MOCK_USERS = [
  {
    id: 1,
    username: "admin",
    password: "123",
    full_name: "Quản trị viên Mẫu",
    role: "admin",
    class_ids: [1, 2, 3],
  },
  {
    id: 2,
    username: "gv01",
    password: "123",
    full_name: "Giảng viên Nguyễn A",
    role: "lecturer",
    class_ids: [1, 2],
  },
  {
    id: 3,
    username: "hv01",
    password: "123",
    full_name: "Học viên Trần B",
    role: "student",
    class_ids: [1],
  },
];

export function stripPassword(user) {
  const { password, ...safeUser } = user;
  return safeUser;
}
