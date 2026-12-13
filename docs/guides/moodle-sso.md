# Một cổng Moodle, ba quyết định cho mỗi thao tác

[Tài khoản đăng nhập và trang quản trị Moodle](accounts.md)

Mở [Moodle](http://127.0.0.1:18080/login/index.php) và nhập tài khoản mẫu trên biểu mẫu **Đăng nhập**. Sinh viên và giảng viên dùng cùng một địa chỉ. Nginx chuyển yêu cầu xác thực đến Keycloak nội bộ. Biểu mẫu mang giao diện Moodle và gửi mật khẩu trực tiếp tới luồng đăng nhập của Keycloak qua gateway. Moodle PHP nhận mã OIDC, không lưu mật khẩu mẫu.

[Ảnh máy tính](../../reports/evidence/moodle-compare-2026-12-12/desktop.png) · [Ảnh điện thoại](../../reports/evidence/moodle-compare-2026-12-12/mobile.png) · [16 thao tác và 48 quyết định](../../reports/reviews/moodle-compare.md)

![Kiến trúc lab](../architecture/moodle-keycloak.svg)

## Khởi động hoặc cập nhật

Sau khi chuyển sang cấu trúc thư mục mới, chạy lại `up` để Compose nhận các đường dẫn gắn tệp từ [data/moodle](../../data/moodle/) và [data/sample](../../data/sample/). Lệnh `restart` giữ cấu hình gắn tệp của container cũ. Giữ nguyên hai tệp `.env` và các volume hiện có.

Dùng tài khoản có quyền Docker, chạy từ thư mục gốc. Các lệnh này áp dụng cho lab riêng, không trỏ vào hệ thống trường. Tài khoản mẫu như `sv_01` dùng mật khẩu `KEYCLOAK_LAB_USER_PASSWORD` được tạo trong `infrastructure/keycloak/.env`.

```bash
bash scripts/moodle-sso.sh config
bash scripts/moodle-sso.sh up
bash scripts/moodle-sso.sh test
bash scripts/moodle-sso.sh status
```

- `config` kiểm tra cấu hình bằng file mẫu. `up` dựng lại image, áp dụng gateway và theme, khởi tạo realm thử nghiệm và cập nhật ghi danh mẫu. Cần thực hiện `up` khi nâng cấp từ bản cũ. Chỉ tải lại trang sẽ không loại được cổng 18081 của container cũ.
- Realm mới dùng volume `k6-sso-auth_moodle_realm_v2` vì Keycloak bỏ qua import khi realm đã tồn tại. Volume cũ được giữ lại. Thay đổi thủ công trên realm cũ không tự chuyển sang. Đăng xuất phiên trước hoặc dùng cửa sổ riêng để thử lại. Không dùng `down -v`.
- `test` kiểm tra dữ liệu Moodle, hai ngôn ngữ, các tuyến bị chặn, 6 phiên đăng nhập HTTP và audit. `down` dừng hai project và giữ volume. [Moodle độc lập](moodle-lab.md) ở 8080 không dùng cấu hình này.

## Phân tách trách nhiệm

| Thành phần | Vai trò |
| --- | --- |
| [Gateway](../../infrastructure/moodle/config/nginx/login.conf) | Cổng 18080 phục vụ Moodle, luồng OIDC của realm k6-lab và tài nguyên của theme. Các bước chuyển hướng OIDC giữ nguyên giao thức, máy và cổng. Không chuyển tiếp Keycloak Admin Console, master realm, Admin REST hay Account Console. Cổng quản trị Moodle nội bộ vẫn do Moodle quản lý. |
| [Keycloak](../../infrastructure/keycloak/docker-compose.sso.yml) | Không publish cổng Keycloak, OPA hay Cedar trong profile này. [Theme](../../src/keycloak/themes/moodle/login/login.ftl) cung cấp biểu mẫu. [Client](../../infrastructure/keycloak/config/moodle-client.json) dùng Authorization Code + PKCE S256. Realm tích hợp không tạo client chạy password grant của bộ thử độc lập. |
| [Moodle](../../src/moodle/auth/k6/callback.php) | Kiểm tra chữ ký, issuer, audience, nonce, state, hạn token, email và [sub đã cấp](../../data/moodle/subjects.json). Kiểm tra quyền Moodle vẫn có hiệu lực. |
| [Điểm kiểm tra quyền](../../src/moodle/auth/k6/classes/course_access.php) | Trước trang xem và sửa khóa học, kiểm tra cả những lượt Moodle có thể chặn vì chưa ghi danh. Hook sau require_login kiểm tra các ngữ cảnh khóa học khác. Chỉ sử dụng lại kết quả cho cùng người, cùng khóa và hành động trong một HTTP request. |
| [Decision API](../../src/decision-api/app/main.py) | Đối chiếu token với Keycloak, gọi cả Keycloak UMA, OPA và Cedar qua `/v1/authorize/compare`. Mỗi bản ghi JSONL có `request_id` riêng và `comparison_id` chung cho nhóm ba. |
| Người đánh giá | Đọc audit và metrics cục bộ ở 18000. Cổng này chỉ bind loopback và chưa có phân quyền riêng cho đọc audit. Không công bố API này qua gateway người học. |

Quy tắc thực thi của bản mẫu là chỉ tiếp tục nếu cả ba kết quả hợp lệ và cùng cho phép. Ba kết quả từ chối trả 403 trên trang xem hoặc sửa. Lỗi engine, thiếu kết quả hoặc bất đồng sẽ chặn thao tác và trả 503. Phiên hết hạn cần đăng nhập lại. Đây là quyết định thiết kế của nhóm. FR-06 quy định đối chiếu kết quả, không quy định một thuật toán bỏ phiếu.

## Kiểm tra và đo hiệu năng

Thử `sv_01` với `LMS-ATTT01` để kiểm tra xem được nhưng không sửa được. Thử `sv_huy` để kiểm tra ghi danh đã hủy. Thử `gv_cntt_01` với cả hai khóa để kiểm tra phạm vi phân công. Audit lưu quyết định của từng engine, không ghi mật khẩu hay token. Sự kiện đăng nhập và kết quả lưu dữ liệu sau khi phân quyền thuộc nhật ký riêng của ứng dụng.

```bash
bash scripts/moodle-sso.sh benchmark --warmup-rounds 12 --rounds 120
```

Phép đo bổ sung này dùng token và gọi từng engine qua cùng một API với 14 ca có danh tính. Không dùng tổng thời gian chờ ba engine làm p95 của một engine. Nghiệm thu FR-01–08 vẫn theo [bộ 15 ca](../../data/sample/cases.yaml) và [hướng dẫn kiểm thử](../verification/testing-guide.md) với stack riêng. Mọi kết quả mới nằm trong `reports/runs/`.

Phạm vi đã kiểm tra gồm xem khóa học và mở biểu mẫu sửa. Các nghiệp vụ ghi điểm, nộp bài, tải file, truy cập di động, thu hồi phiên đồng bộ và đồng bộ ghi danh thực cần kiểm tra riêng. CLI, quản trị viên site và trang cấp site nằm ngoài điểm kiểm tra khóa học. Lab chỉ dùng HTTP loopback, chưa đủ điều kiện mở ra Internet.

Tham chiếu [Keycloak về reverse proxy](https://www.keycloak.org/server/reverseproxy), [hostname](https://www.keycloak.org/server/hostname) và [Moodle 4.5.8 require_login](https://github.com/moodle/moodle/blob/v4.5.8/lib/moodlelib.php#L2254).
