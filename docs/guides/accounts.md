# Đăng nhập và quản trị lab

## Moodle tích hợp Keycloak

Mở [Moodle ở cổng 18080](http://127.0.0.1:18080/login/index.php) sau khi [khởi động lab tích hợp](moodle-sso.md). Dùng cửa sổ riêng cho từng vai trò để tránh dùng lại phiên đăng nhập.

| Mục đích                                                                            | Tên đăng nhập                               | Mật khẩu khởi tạo            |
| ----------------------------------------------------------------------------------- | ------------------------------------------- | ---------------------------- |
| Học An toàn thông tin hoặc Giải tích                                                | `sv_01` hoặc `sv_02`                        | `KEYCLOAK_LAB_USER_PASSWORD` |
| Thử ghi danh đã hủy                                                                 | `sv_huy`                                    | `KEYCLOAK_LAB_USER_PASSWORD` |
| Giảng dạy hoặc thử giảng viên kiêm hai Khoa                                         | `gv_cntt_01`, `gv_toan_01`, `gv_kiem_2khoa` | `KEYCLOAK_LAB_USER_PASSWORD` |
| [Đăng nhập quản trị Moodle](http://127.0.0.1:18080/login/index.php?loginredirect=0) | `MOODLE_ADMIN_USER`, mặc định `admin`       | `MOODLE_ADMIN_PASSWORD`      |

Sau khi đăng nhập bằng quản trị viên Moodle, mở [Quản trị hệ thống](http://127.0.0.1:18080/admin/search.php). Dùng tài khoản sinh viên hoặc giảng viên để kiểm thử phân quyền. Quản trị viên site được miễn kiểm tra khóa học của plugin K6.

## Nơi lưu thông tin đăng nhập

Đọc đúng biến trên máy lab từ thư mục gốc. Các lệnh sau hiển thị mật khẩu trên terminal, nên dừng chia sẻ màn hình trước khi chạy.

```bash
grep '^KEYCLOAK_LAB_USER_PASSWORD=' infrastructure/keycloak/.env
grep -E '^(MOODLE_ADMIN_USER|MOODLE_ADMIN_PASSWORD)=' infrastructure/moodle/.env
```

- [Keycloak độc lập](../../infrastructure/keycloak/README.md) dùng `KEYCLOAK_ADMIN_USER` (mặc định `lab-admin`) và `KEYCLOAK_ADMIN_PASSWORD` trong `infrastructure/keycloak/.env`. Bản tích hợp không công khai Keycloak Admin Console.
- [Moodle độc lập](moodle-lab.md) dùng `MOODLE_URL` và `LAB_USER_PASSWORD` trong `infrastructure/moodle/.env` cho tài khoản học tập cục bộ.
- Các biến trên được dùng khi khởi tạo. Nếu đã đổi mật khẩu trong ứng dụng, sửa `.env` không tự đổi mật khẩu của tài khoản trong cơ sở dữ liệu đã tồn tại.

[Danh sách người dùng và ghi danh](../../data/sample/data.json) · [Ánh xạ định danh OIDC](../../data/moodle/subjects.json) · [Cấu hình triển khai](configuration.md)
