# Moodle, Keycloak và lựa chọn bộ máy phân quyền

> Bằng chứng lịch sử của bản mỗi lượt chọn một engine. [Bản kiểm tra mới](moodle-compare.md) so sánh cả ba trong cùng một thao tác.

**Ngày kiểm tra 12/12/2026.** Khuyến nghị thử nghiệm tiếp với **Keycloak cho đăng nhập và Cedar cho quyết định quyền**. Trong ba lượt đo, Cedar có p95 thấp nhất cả ba lần. P95 gộp chỉ thấp hơn OPA 0,412 ms. Nếu đơn vị đã vận hành Rego, số liệu này chưa đủ để biện minh cho chi phí chuyển hệ thống.

![Kiến trúc Compose đề xuất và cấu hình trong kho](../../docs/architecture/moodle-keycloak.svg)

[Hướng dẫn chạy](../../docs/guides/moodle-sso.md) · [Mã plugin](../../src/moodle/auth/k6/) · [Cấu hình Keycloak](../../infrastructure/keycloak/config/moodle-client.json) · [Kết quả từng ca](../evidence/moodle-sso-2026-12-12/http-checks.txt)

## 1. Đường đi thực tế của quyền

Ở lab độc lập, [bootstrap](../../infrastructure/moodle/container/bootstrap/lab.php) dùng tài khoản manual, quyền ghi danh và capability của Moodle. Việc có cùng username ở hai hệ thống chưa tạo phiên SSO. Bản tích hợp thêm client OIDC riêng, ánh xạ sub với sáu tài khoản và truyền access token từ phiên Moodle đến [Decision API](../../src/decision-api/app/main.py). Keycloak xác minh token cho **cả ba** phương án. Chỉ phương án Keycloak UMA dùng thêm Authorization Services để quyết định quyền.

[Kiểm thử HTTP](../../scripts/verification/verify_moodle_sso.py) đi từ trang đăng nhập qua biểu mẫu Keycloak, callback và dashboard tới khóa học. Kiểm tra cả yêu cầu không token và callback từ phiên khác. Với mỗi engine có 6 lần đăng nhập, 12 lượt mở khóa học và 4 lượt mở biểu mẫu sửa. Bảng dưới áp dụng cho cả ba engine.

| Tài khoản | LMS-ATTT01 | LMS-GT01 |
| --- | --- | --- |
| gv_cntt_01 | Xem và sửa | Chặn tại Moodle |
| gv_toan_01 | Chặn tại Moodle | Xem và sửa |
| gv_kiem_2khoa | Chặn tại Moodle | Chặn tại Moodle |
| sv_01 | Xem được, chặn sửa tại API | Chặn tại Moodle |
| sv_02 | Chặn tại Moodle | Xem được, chặn sửa tại API |
| sv_huy | Ghi danh bị đình chỉ | Chặn tại Moodle |

Trong 48 lượt kiểm tra trang, Moodle chặn 24 lượt trước khi cần gọi API. [24 bản ghi quyết định còn lại](../evidence/moodle-sso-2026-12-12/course-audit.jsonl) gồm 18 cho phép và 6 từ chối. Quyền sửa được kiểm tra bằng việc mở biểu mẫu, chưa thử lưu thay đổi. Công cụ dùng HTTP và cookie, không chạy JavaScript của trình duyệt.

Với [15 ca chung](../../data/sample/cases.yaml) ở chế độ lab, cả ba engine khớp 15/15, có đủ 45/45 bản ghi và 36 lần kiểm tra lý do từ chối không phát hiện vi phạm. Đây là phép đối chiếu với bảng kỳ vọng của dự án. Quy tắc giảng viên kiêm nhiệm chỉ dùng khoa chính trong CT06 và quy tắc xử lý hủy ghi danh cần được chủ nghiệp vụ xác nhận trước khi áp dụng cho trường.

## 2. Đo API khi đã đăng nhập

[Trình đo](../../scripts/verification/benchmark_engines.py) lấy token trước bằng Authorization Code + PKCE của client k6-moodle. Mỗi yêu cầu tới cùng `POST /v1/authorize` có introspection, gọi một engine và ghi audit. Kết quả dùng `client_ms` từ lúc gửi HTTP tới khi đọc hết phản hồi. Thời gian nhập mật khẩu, đổi code, tải trang Moodle và kiểm tra ghi danh nằm ngoài phép đo. Từng engine có phạm vi đo nội bộ khác nhau nên không dùng `engine_latency_ms` để xếp hạng.

- 14 ca có danh tính, mỗi lượt chạy gồm 12 vòng làm nóng và 120 vòng đo. Luân phiên engine bắt đầu mỗi vòng, lần lượt gọi ba engine cho cùng một ca. Một kết nối HTTP keep-alive, một yêu cầu tại một thời điểm.
- 3 lượt liên tiếp trên cùng các tiến trình, 5.040 mẫu đo mỗi engine. Không có lỗi HTTP hay sai lệch kết quả. Phân vị gộp tính lại từ toàn bộ mẫu hợp lệ bằng [nội suy tuyến tính](../../src/decision-api/app/audit.py). Mỗi số tính theo ms.
- LM09 không có tài khoản phát token nên chỉ chạy trong bộ lab 15 ca. Trong [bằng chứng FR-08 trước đây](../engine-comparison.md), LM09 chiếm toàn bộ 750 yêu cầu Keycloak chậm nhất do từ chối cấp token trước khi gọi UMA. Phép đo SSO bổ sung này nằm ngoài nghiệm thu FR-08.

| Engine | p95 lượt 1 | p95 lượt 2 | p95 lượt 3 | p50 gộp | p95 gộp | p99 gộp |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cedar | 5,419 | 4,081 | 4,147 | 3,384 | **4,886** | 5,868 |
| OPA | 5,872 | 4,413 | 4,462 | 3,689 | **5,298** | 6,433 |
| Keycloak UMA | 7,674 | 5,241 | 5,079 | 4,203 | **6,861** | 8,500 |

| Lượt | Cấu hình, thông số máy và phân vị | Dữ liệu đo |
| --- | --- | --- |
| 1 | [JSON](../evidence/moodle-sso-2026-12-12/run-1-summary.json) | [CSV nén](../evidence/moodle-sso-2026-12-12/run-1-raw_latencies.csv.gz) |
| 2 | [JSON](../evidence/moodle-sso-2026-12-12/run-2-summary.json) | [CSV nén](../evidence/moodle-sso-2026-12-12/run-2-raw_latencies.csv.gz) |
| 3 | [JSON](../evidence/moodle-sso-2026-12-12/run-3-summary.json) | [CSV nén](../evidence/moodle-sso-2026-12-12/run-3-raw_latencies.csv.gz) |

Máy Linux i5-11400H, RAM 15,4 GiB, Python 3.12.16. Chạy native trên loopback với Moodle 4.5.8, PHP 8.3, PostgreSQL 16 dành cho Moodle, Keycloak 26.4.7 dùng dev-mem, OPA 1.9.0, Cedar biên dịch release. PHP dùng máy chủ phát triển, đường dẫn file và kết nối PostgreSQL được điều chỉnh cho thư mục tạm. Docker daemon từ chối truy cập. Đã kiểm tra Compose render, mạng, volume, cổng và URI. Chưa chạy tổ hợp Nginx, Apache và Keycloak dùng PostgreSQL trong Docker. Trường Docker trong JSON ghi phiên bản CLI. Git HEAD là mốc nền của cây làm việc có thay đổi.

## 3. Quyết định trước khi áp dụng

| Phương án | Khi nên chọn | Việc cần thực hiện |
| --- | --- | --- |
| Keycloak + Cedar | Nhóm muốn kiểm tra schema và lần theo mã policy cho từng quyết định | Quản lý entity, đồng bộ ghi danh và đo thời gian thu hồi quyền |
| Keycloak + OPA | Đã có quy trình vận hành Rego và cần dùng chung luật cho nhiều dịch vụ | Kiểm soát phiên bản dữ liệu, quy trình phát hành và hoàn tác |
| Keycloak + UMA | Ưu tiên quản lý tập trung, ít loại tài nguyên và ít biến động | Kiểm tra chi phí cập nhật role, resource và permission khi đổi lớp |

Lượt đầu chậm hơn cả hai lượt sau. Chưa thể suy ra tải cực đại hay cam kết thời gian phản hồi giờ thi. Bước nghiệm thu tiếp cần chạy từ volume trống trên máy có Docker, xác nhận đăng nhập và đăng xuất bằng trình duyệt, thay đổi ghi danh giữa phiên, thử sự cố IdP/API và đo tải đồng thời trên dữ liệu đại diện. Phải kiểm soát cả đường ghi điểm, tệp và API di động trước khi áp dụng rộng. Chưa có xác nhận đây là quy chế chính thức của Trường Đại học Sư phạm Thành phố Hồ Chí Minh.
