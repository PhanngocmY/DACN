# Kiểm tra Moodle và ba engine ngày 12/12/2026

[Trang đăng nhập máy tính](../evidence/moodle-compare-2026-12-12/desktop.png) · [Điện thoại](../evidence/moodle-compare-2026-12-12/mobile.png) · [Các thao tác HTTP](../evidence/moodle-compare-2026-12-12/http-checks.txt) · [Audit JSONL](../evidence/moodle-compare-2026-12-12/decisions.jsonl)

## Cách kiểm tra

Đã dùng bản lab tạm với Nginx 1.24, PHP 8.3, Moodle 4.5.8, PostgreSQL 16 cho Moodle, Keycloak 26.4.7 dev-mem, Decision API, OPA và Cedar release. Gateway dùng cổng 19080 và API dùng 19000 để không trùng các container hiện có. Bản tạm thay địa chỉ Docker bằng loopback và điều chỉnh đường dẫn, cổng PHP cùng callback cho môi trường thử. Đã dừng các tiến trình tạm sau khi lấy bằng chứng.

[Trình kiểm thử](../../scripts/verification/verify_moodle_sso.py) chỉ theo chuyển hướng cùng địa chỉ Moodle. Sáu tài khoản mẫu đã đăng nhập thành công. Callback khác phiên bị từ chối. Kiểm tra đường dẫn quản trị, master realm và account của Keycloak trả 404 tại gateway. Ảnh được chụp bằng Chrome headless. Đăng nhập và truy cập khóa học được kiểm tra bằng HTTP có cookie.

## Kết quả

| Thao tác | Cho phép | Từ chối | Bản ghi |
| --- | ---: | ---: | ---: |
| Xem 2 khóa với 6 người dùng | 4 | 8 | 36 |
| Mở biểu mẫu sửa với 4 người có quyền xem | 2 | 2 | 12 |
| Tổng | 6 | 10 | 48 |

Mỗi dòng kiểm tra ghi mã đối chiếu ở cột cuối. Tra `comparison_id` trong JSONL để lấy ba dòng có cùng chủ thể, thao tác, tài nguyên và ba `request_id` khác nhau. Tất cả 16 nhóm đều thống nhất, gồm cả lượt từ chối sinh viên đã hủy ghi danh. Đã kiểm tra HTTP 403 cho 10 lượt bị chặn. Kết quả này phản ánh quyết định quyền trước khi tiếp tục xử lý ở Moodle. Không suy ra rằng việc lưu nội dung đã thành công.

Đã thử riêng đường benchmark có token cho 14 ca có danh tính, mỗi ca một lần trên ba engine, khớp 42/42. Không dùng 42 lượt này để tính p95. [Báo cáo đo trước đây](moodle-sso-benchmark.md) áp dụng cho triển khai cũ. Để nghiệm thu vẫn cần đối chiếu đầy đủ cả 15 ca theo [SRS §4.1 và HD §11](../../docs/specifications/originals/README.md).

## Trạng thái triển khai

Docker socket từ chối quyền và sudo không tương tác yêu cầu mật khẩu. Đã kiểm tra cấu hình Compose, chưa thể tái tạo các container ở cổng 18080 và xác nhận gỡ cổng 18081 cũ. Cấu hình mới không publish cổng Keycloak. Phải xác nhận bằng [quy trình nâng cấp](../../docs/guides/moodle-sso.md) trước khi đánh dấu bản Docker đã chuyển đổi. NFR-03 vẫn chờ dựng trên máy sạch.
