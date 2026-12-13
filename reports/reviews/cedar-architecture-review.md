# Rà soát hạ tầng và phân quyền Cedar

Ngày 12/12/2026 · Mã nguồn tại thư mục làm việc trên nền `78e3f9f`, gồm cả thay đổi cục bộ.

**Kết luận có thể kiểm chứng.** Mỗi engine khớp 15/15 ca của đề tài. Trong 48 tổ hợp kiểm tra bổ sung, mỗi engine khớp 48/48 kết quả suy ra từ R1–R3. Cả 12 quyết định cho phép của Cedar đều ghi đúng một mã luật. Các con số này chỉ áp dụng cho dữ liệu mẫu. Chưa có bằng chứng nghiệm thu trên máy mới theo NFR-03.

## Căn cứ đánh giá và giới hạn kết luận

**Tài liệu nào đặt ra tiêu chí?** [SRS-TTTN-K6 bản 0.9 ngày 25/10/2026](../../docs/specifications/originals/README.md) là đặc tả dự thảo của đề tài. [HD-TTTN-K6 ngày 05/11/2026](../../docs/specifications/originals/README.md) hướng dẫn cách kiểm tra. Mục 4.1 của SRS yêu cầu đồng thời khớp quyền, có nhật ký, có p95 trên cùng số lần lặp và dựng lại được trên máy mới. Các tài liệu này không đưa ra thang điểm “tốt”, “khá” hay mức ưu tiên sửa lỗi.

| Điều cần chứng minh | Nguồn quy định | Nguồn đối chiếu và kết luận |
| --- | --- | --- |
| Sửa đề cương đúng khoa, chặn khác khoa | SRS §3.2 FR-01, FR-02 | [CT01, CT03–CT06](../../data/sample/cases.yaml#L3), [hai luật đề cương](../../policies/cedar/policies.cedar#L4). CT02 về quyền **xem** xuất phát từ bảng ca. CT06 về khoa phụ còn chờ xác nhận nghiệp vụ. |
| Ghi danh và phân công giảng dạy | SRS §3.2 FR-03–FR-05 | [LM01–LM08](../../data/sample/cases.yaml#L51), [ba luật khóa học](../../policies/cedar/policies.cedar#L32) và [kiểm tra ghi danh mâu thuẫn](../../src/cedar-service/src/domain.rs#L56). |
| Cùng kết quả trên cùng bộ ca | SRS §3.2 FR-06, §3.4 NFR-02, HD §5, §7 | [Bảng 15 ca](../../data/sample/cases.yaml) có 5 cho phép và 10 từ chối. [Nhật ký ngày 12/12](../evidence/cedar-review-2026-12-12/audit.jsonl) dòng 1–45 khớp kỳ vọng trên cả ba engine. LM09 là ca chủ thể lạ. |
| Nhật ký và lý do từ chối | SRS §3.2 FR-07, §3.3 DR-04, §3.4 NFR-04 | [Trích nhật ký HTTP](../evidence/cedar-review-2026-12-12/http.txt) dòng 53–97 ghi 45 lần đọc theo mã yêu cầu. [Hàm kiểm tra](../../scripts/verification/support.py#L120) kiểm tra lý do trống và mã người dùng, tài nguyên khác trong 30 lần từ chối của bộ chung cùng 6 lần từ chối bổ sung. Phép thử chỉ bao phủ các mẫu định danh được kiểm tra. |
| p95 trên cùng bộ ca lặp lại | SRS §3.2 FR-08, §4.1, HD §5, §7 FR-08, §12 | [Thông số lượt đo 11/12](../evidence/FR-08/summary.json) và [45.000 mẫu](../evidence/FR-08/raw_latencies.csv.gz). Có số liệu cùng đường API. Phân tích riêng LM09 ở mục 4 do người rà soát thực hiện. |
| Dựng lại được trên máy mới | SRS §3.4 NFR-03, §4.1, HD §11 | [Nhật ký kiểm thử](../evidence/cedar-review-2026-12-12/tests.txt) chứng minh cấu hình Compose hợp lệ và các kiểm thử cục bộ đạt. Chưa chứng minh được bước dựng Docker trên máy mới. |
| Phân quyền trên Moodle đang dạy | SRS §1.2, §2.1, DR-03 | Nằm ngoài phạm vi đợt thực tập. Việc tích hợp là hướng mở rộng, không dùng để trừ điểm nghiệm thu đề tài. |

### Dữ liệu đến từ đâu?

Đối chiếu trực tiếp với [gói ZIP mẫu kèm đề tài](../../docs/specifications/originals/README.md), thư mục `N06_K6_Phan_quyen/`. Trong `README.md`, phần “Kết quả mong đợi” ghi 15 ca và yêu cầu xác nhận CT06 với giảng viên. Phần đầu xác định dữ liệu là giả lập. Hai tệp sau trùng từng byte với bản trong ZIP.

| Tệp đang dùng | SHA-256 của nội dung |
| --- | --- |
| [cases.yaml](../../data/sample/cases.yaml) | `bcfa769f91fadb9431a90880ea0c9d50515f3c54045fbb6d067599163da81fb0` |
| [data.json](../../data/sample/data.json) | `68006d8d461bc8b4b6030ebe8116a7e25466b4f9c61386c6a3dbe1271492bcf4` |

Gói ZIP cung cấp [bốn luật mẫu](../../data/examples/cedar-policies.cedar). [Năm luật triển khai](../../policies/cedar/policies.cedar) tách quyền xem khóa thành hai trường hợp sinh viên và giảng viên, thêm kiểm tra vai trò cùng mã luật. [R1–R4](../../docs/specifications/authorization-rules.md#L31) là cách dự án cụ thể hóa yêu cầu. SRS §1.4 và HD §6 còn nhắc đến bảng `curriculum.syllabus` của DB_CTDT bản lab. Lần rà soát này chưa đối chiếu bảng đó hoặc văn bản phê duyệt của HCMUE. Không thể coi bộ mẫu là quy chế chính thức của trường.

**Kiểm tra bổ sung của người rà soát.** Hai ca [EDGE01, EDGE02](../../scripts/verification/verify_conformance.py#L53) nằm trong script của dự án, tách khỏi 15 ca gốc. Trong nhật ký 12/12, dòng 46–51 là sáu quyết định cho hai ca này. Dòng 52–195 là nguồn lập [ma trận 48 tổ hợp](../evidence/cedar-review-2026-12-12/matrix.csv), mỗi tổ hợp có ba quyết định. Kỳ vọng mở rộng được suy ra từ R1–R3, chưa có bảng đáp án độc lập từ trường cho toàn bộ 48 tổ hợp.

**Cơ sở chuyên môn.** Dùng [NIST SP 800-162](https://csrc.nist.gov/pubs/sp/800/162/upd2/final) để nhận diện điều kiện dựa trên thuộc tính, [OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) để phân biệt quyền theo vai trò, thuộc tính và quan hệ. Cedar biểu diễn vai trò bằng thuộc tính chuỗi, ghi danh và phân công bằng tập người dùng. Cách phân loại này không chứng minh hệ thống đạt chứng nhận bảo mật.

## 1. Phạm vi và bằng chứng

| Kiểm tra | Kết quả |
| --- | --- |
| Compose 5.8.1 | Cấu hình gốc và 5 cấu hình riêng đều hợp lệ. Tệp import Keycloak trên máy khớp dữ liệu do trình tạo realm dựng từ cấu hình hiện tại. |
| `bash scripts/run-tests.sh` với Python 3.12 và thư viện của Decision API | 36/36 kiểm thử đạt, gồm 15 kiểm thử ứng dụng và policy, 11 hạ tầng, 10 Moodle. |
| Rust 1.89, `cedar-policy` 4.15.0 theo Cargo.lock | 5/5 kiểm thử đạt. `--check` nạp 5 policy và 12 thực thể, gồm 6 người dùng, 4 tài nguyên, 2 hành động. |
| OPA 1.9.0 | `opa check --strict` đạt, `opa test` đạt 17/17. |
| [Kiểm thử qua HTTP](../../scripts/verification/verify_conformance.py) | Mỗi engine đạt 15/15 ca chung và 2/2 ca tài nguyên lạ. Đọc lại 45/45 bản ghi của bộ chung. Bộ kiểm tra lý do từ chối không phát hiện lộ mã định danh khác trong 36 phản hồi. |
| [Ma trận mở rộng](../evidence/cedar-review-2026-12-12/matrix.csv) | 6 người × 4 tài nguyên × 2 hành động. 144 quyết định khớp R1–R3. Mỗi engine có 12 lần cho phép và 36 lần từ chối. Các ca chung có phần giao với ma trận này. |

Docker từ chối truy cập socket. Kiểm thử HTTP chạy các tiến trình thật trên loopback, dùng Keycloak 26.4.7 với Java 21, realm tạm và DB trong bộ nhớ, OPA, bản dựng phát triển của Cedar và FastAPI. Chế độ xác định người dùng là `lab_subject`. Các tiến trình đã dừng. Chưa kiểm thử triển khai container, PostgreSQL của stack, luồng Bearer thực tế hay thao tác Moodle trong lần này. Phần hiệu năng dưới đây dùng số liệu lưu ngày 11/12.

## 2. Luồng quyết định và cách tổ chức luật

[Compose gốc](../../docker-compose.yml) nối Decision API, Keycloak, OPA và Cedar qua `authz_net`. Cấu hình đã kết xuất chỉ công bố bốn dịch vụ này trên `127.0.0.1`. PostgreSQL của Keycloak ở mạng nội bộ riêng. [Moodle](../../infrastructure/moodle/docker-compose.yml) chạy độc lập và thực thi vai trò của Moodle. Plugin gọi Decision API [đang để sau phạm vi SRS](../../docs/architecture/system-overview.md).

1. [Decision API](../../src/decision-api/app/main.py) xác định chủ thể. Đường `/v1/authorize` chọn một engine theo yêu cầu. Đường `/v1/authorize/compare` gọi lần lượt cả ba. Cờ `consistent` cần ba quyết định giống nhau và không có lỗi. Kiểm tra đúng nghiệp vụ vẫn cần so với kết quả kỳ vọng.
2. [Container Cedar](../../infrastructure/cedar-service/docker-compose.yml) gắn thư mục policy và [dữ liệu chung](../../data/sample/data.json) chỉ đọc, chạy dưới tài khoản riêng, bỏ Linux capabilities. [main.rs](../../src/cedar-service/src/main.rs) đọc đường dẫn khi khởi động. [domain.rs](../../src/cedar-service/src/domain.rs) chuyển dữ liệu thành thực thể và kiểm tra quan hệ. Tệp `data/examples/cedar-policies.cedar` chỉ là ví dụ.
3. [engine.rs](../../src/cedar-service/src/engine.rs) kiểm tra policy ở chế độ Strict theo [schema](../../policies/cedar/schema.cedarschema), kiểm tra thực thể và yêu cầu, rồi đánh giá với ngữ cảnh trống. Kiểm tra kiểu hỗ trợ phát hiện lỗi cấu trúc. Ý nghĩa nghiệp vụ vẫn cần kiểm thử riêng. Xem [tài liệu validation của Cedar](https://docs.cedarpolicy.com/policies/validation.html).
4. Cedar mặc định từ chối khi không có `permit` phù hợp. Một `forbid` phù hợp sẽ có ưu tiên cao hơn. Cedar bỏ qua luật lỗi khi kết hợp kết quả, còn dịch vụ Rust chủ động kiểm tra diagnostics và trả lỗi 500 khi có lỗi đánh giá. Decision API chuyển lỗi này thành 503 cho yêu cầu đơn. Xem [thuật toán Cedar](https://docs.cedarpolicy.com/auth/authorization.html).

### Đối chiếu [năm luật đang chạy](../../policies/cedar/policies.cedar) với [đặc tả](../../docs/specifications/authorization-rules.md)

| Nhóm | Điều kiện và cách phân quyền | Số lần khớp trong 48 ca |
| --- | --- | ---: |
| R1 · `fr01_syllabus_view`, `fr01_syllabus_edit` | Vai trò giảng viên và khoa chính trùng khoa đề cương. Dùng thuộc tính (ABAC). | 3 xem, 3 sửa |
| R2 · `fr03_course_view_enrolled` | Vai trò sinh viên và có quan hệ ghi danh với chính khóa học (ReBAC). Chỉ xem. | 2 xem |
| R3 · `fr05_course_view_instructor`, `fr05_course_edit_instructor` | Vai trò giảng viên và có tên trong danh sách phân công của khóa. | 2 xem, 2 sửa |
| Mặc định | Không có luật phù hợp. Các ca này có `determining_policies` rỗng và lý do chung. | 36 từ chối |

Quyền sửa đề cương hiện áp dụng cho **mọi giảng viên cùng khoa chính**, kể cả khi chưa được phân công dạy. Đây là hệ quả của R1. Trong khi đó, sinh viên CNTT có thể xem khóa Giải tích nếu đã ghi danh. Việc khác khoa không cản quyền R2. Cần xác nhận với chủ sở hữu nghiệp vụ trước khi áp dụng các giả định này cho trường. SRS yêu cầu sửa đề cương đúng khoa, còn quyền xem được cụ thể hóa trong CT02. [CT06](../../data/sample/cases.yaml) vẫn ghi cần xác nhận về khoa phụ, trong khi [báo cáo FR-06](../evidence/FR-06/conformance_matrix.md) ghi đã xác nhận. Kết quả thử chỉ chứng minh cách hệ thống xử lý hiện tại.

**Nên giữ một tệp policy với năm luật** ở quy mô này. Tách xem và sửa giúp truy vết từng hành động. Khi thay đổi, kiểm tra tính duy nhất của `@id`, ánh xạ mã lý do trong Rust và tập hành động tương ứng ở cả ba engine. Chỉ bổ sung `forbid` khi có quy tắc cấm phải thắng mọi quyền được cấp. Nếu tách tệp theo miền sau này, cần cập nhật bộ nạp hiện chỉ đọc một tệp và kiểm tra toàn bộ tập luật sau khi ghép.

## 3. Các điểm cần xử lý theo thứ tự ưu tiên

Các mức dưới đây là nhận định kỹ thuật của người rà soát. Mức cao dành cho tình huống có thể cấp sai quyền, đọc dữ liệu ngoài thẩm quyền hoặc giữ quyền đã thu hồi khi chuyển sang môi trường tương ứng. Mức trung bình dành cho khác biệt hợp đồng, kiểm soát dữ liệu và vận hành cần bổ sung bằng chứng. Đây là cách xếp thứ tự xử lý, không phải thang điểm của SRS hoặc kết quả kiểm thử xâm nhập.

Các vị trí cần đối chiếu gồm [quy tắc chuyển đổi sang boolean của Python](https://docs.python.org/3.12/library/stdtypes.html#truth-value-testing), [xác định chủ thể](../../src/decision-api/app/main.py#L135), [API đọc nhật ký và số đo](../../src/decision-api/app/main.py#L387), [nạp dữ liệu Cedar](../../src/cedar-service/src/main.rs#L119), [lệnh khởi động OPA](../../infrastructure/opa/docker-compose.yml#L12) và [import Keycloak](../../infrastructure/keycloak/docker-compose.yml#L16).

| Ưu tiên | Quan sát và tác động | Tiêu chí hoàn thành đề xuất |
| --- | --- | --- |
| Cao | Adapter [Cedar](../../src/decision-api/app/engines/cedar.py#L55) và [OPA](../../src/decision-api/app/engines/opa.py#L57) ép `allow` bằng `bool()` và tạo lại quyết định. Giá trị sai kiểu hoặc mâu thuẫn có thể làm kết quả chuyển thành cho phép. Chưa thấy phản hồi sai trong ma trận. | Bắt buộc boolean đúng kiểu, khớp `decision`. Phản hồi sai hợp đồng phải thành lỗi engine, có nhật ký và không cấp quyền. Thêm kiểm thử hợp đồng cho cả hai adapter. |
| Cao trước khi mở ra mạng | [Chế độ lab](../../infrastructure/decision-api/docker-compose.yml) nhận `subject` do bên gọi cung cấp. API đọc audit và metrics chưa kiểm tra quyền riêng. Cedar tin danh tính do bên gọi gửi. | Tách cấu hình triển khai, bắt buộc danh tính đã kiểm chứng và xác minh token dành cho API, chỉ dịch vụ tin cậy được gọi PDP, giới hạn quyền đọc nhật ký và cố định engine thực thi phía máy chủ. |
| Cao trước khi dùng quyền động | Cedar giữ dữ liệu lúc khởi động. OPA đang chạy không có tùy chọn theo dõi thay đổi. Keycloak lưu vai trò riêng. [Import khi khởi động bỏ qua realm đã tồn tại](https://www.keycloak.org/server/importExport). Kiểm tra sức khỏe chưa chứng minh ba engine cùng phiên bản quyền. | Ghi phiên bản dữ liệu và policy, cập nhật realm có kiểm soát, kiểm tra lại sau thu hồi quyền và xác nhận thời hạn hiệu lực. Kiểm thử thay đổi ghi danh khi hệ thống đang chạy, gồm cả token đã cấp. |
| Trung bình | R2 phụ thuộc bộ nạp. Cedar từ chối khởi động nếu ghi danh và hủy ghi danh mâu thuẫn. [OPA](../../policies/opa/authz.rego) kiểm tra hủy ngay khi đánh giá. Chế độ `CEDAR_ENTITIES_PATH` bỏ qua bước chuyển đổi dữ liệu chung. Trường khoa hiện có kiểu chuỗi, chưa kiểm tra danh mục khoa hợp lệ. | Thống nhất kiểm tra đầu vào trước khi phát hành. Loại khoa trống, vai trò ngoài danh mục và quan hệ sai. Chỉ dùng dữ liệu thực thể thay thế trong kiểm thử có chủ đích. |
| Trung bình | R4 ghi hành động ngoài danh sách trả `deny`. [Mô hình API](../../src/decision-api/app/models.py) và Cedar trả HTTP 422. Nhật ký quyết định được ghi sau bước xác thực và kiểm tra đầu vào. | Phân biệt 422 dữ liệu sai, 401 xác thực thất bại, 200 từ chối nghiệp vụ và 503 lỗi dịch vụ. Xác định phạm vi FR-07 cho các lần gọi bị loại trước khi đánh giá. |
| Trung bình | [Audit JSONL](../../src/decision-api/app/audit.py) đọc cả tệp khi truy vấn hoặc tổng hợp. Xoay log Docker không quản lý tệp trong volume riêng. | Đặt thời gian lưu, giới hạn dung lượng và kiểm thử truy vấn trên dữ liệu lớn. Gắn cùng mã theo dõi giữa API và Cedar. |

## 4. Đánh giá công bằng hiệu năng

Đã đọc lại [CSV gốc FR-08](../evidence/FR-08/raw_latencies.csv.gz). Có 45.000 bộ khóa duy nhất theo engine, vòng lặp và mã ca. Tất cả trả HTTP 200 và khớp kỳ vọng. Đã đối chiếu [kết quả FR-06](../evidence/FR-06/conformance_results.json) với 45 [bản ghi FR-07](../evidence/FR-07/decisions.jsonl) theo request ID.

**p95 tính bằng mili giây**, nội suy tuyến tính theo [hàm của dự án](../../src/decision-api/app/audit.py#L33). Cột đầu là toàn bộ tải chuẩn. Hai cột tiếp theo phân tích theo nhóm, giữ nguyên bộ gốc.

| Engine | Client · 15 ca (15.000 mẫu) | Client · 14 ca chủ thể đã biết (14.000) | Client · LM09 (1.000) | `latency_ms` · 15 ca |
| --- | ---: | ---: | ---: | ---: |
| Cedar | 1,533 | 1,533 | 1,510 | 0,973 |
| OPA | 2,040 | 2,043 | 1,981 | 1,401 |
| Keycloak | 20,694 | 3,525 | 24,936 | 19,786 |

**Vì sao LM09 quan trọng.** Cả 750 yêu cầu chậm nhất của Keycloak xét theo `client_ms` đều là LM09. Với người dùng lạ, [adapter Keycloak](../../src/decision-api/app/engines/keycloak.py#L164) dừng tại bước xin token, trước UMA. Cedar dừng khi tra thực thể và ghi thời gian nội bộ bằng 0. OPA vẫn đánh giá Rego. Ca này cần cho kiểm thử nghiệp vụ, đồng thời làm thay đổi ý nghĩa của p95 chung. Chênh lệch khoảng 20,3 lần trong [báo cáo trước](../engine-comparison.md) mô tả thời gian gọi adapter trên hỗn hợp đó. Không thể suy ra tốc độ tương đối của thuật toán đánh giá policy.

- [`client_ms`](../../scripts/verification/support.py#L205) đo từ lúc gửi HTTP đến khi đọc xong phản hồi. Đây là thước đo chung phù hợp nhất cho trải nghiệm gọi API trong bài thử.
- [`latency_ms`](../../src/decision-api/app/main.py#L208) đo quanh lời gọi adapter, loại thời gian phân giải chủ thể và ghi audit.
- `engine_latency_ms` của Cedar đo riêng `is_authorized`. OPA và Keycloak đo các lượt HTTP. Chỉ nên dùng số này để chẩn đoán từng dịch vụ.
- [Trình đo](../../scripts/verification/benchmark_engines.py#L247) chạy tuần tự từng engine theo thứ tự cố định. Lần đo tới nên xoay thứ tự, lặp nhiều lượt độc lập, báo cáo cả lỗi và độ biến động, tách tải đồng thời khỏi phép đo tuần tự. Lưu phiên bản mã, dữ liệu, policy và trạng thái cache cùng kết quả.

HD §12 cảnh báo về so sánh khác phạm vi thời gian. Có thể kiểm tra trực tiếp vị trí đặt đồng hồ tại [Cedar](../../src/cedar-service/src/engine.rs#L204), [OPA](../../src/decision-api/app/engines/opa.py#L42) và [Keycloak](../../src/decision-api/app/engines/keycloak.py#L123). Nhận định về chênh lệch 20,3 lần dựa trên phép chia 19,786 / 0,973 ở cột `latency_ms`. Ba giá trị `client_ms` dùng cột dữ liệu khác.

### Tính lại bảng p95 từ dữ liệu gốc

Chạy đoạn sau tại thư mục gốc. Mỗi dòng kết quả lần lượt cho biết engine, số mẫu, bốn cột p95 theo thứ tự trong bảng và số lần LM09 xuất hiện trong 750 mẫu chậm nhất theo `client_ms`.

```bash
PYTHONPATH=src/decision-api python3 - <<'PY'
import csv, gzip
from app.audit import percentile
from scripts.verification.support import ENGINES, load_cases

expected = {case["id"]: case["expected"] for case in load_cases()}
with gzip.open("reports/evidence/FR-08/raw_latencies.csv.gz", "rt") as source:
    rows = list(csv.DictReader(source))
assert len(rows) == 45000
assert all(r["http_status"] == "200" and r["decision"] == expected[r["case_id"]] for r in rows)

def p95(group, key="client_ms"):
    return percentile([float(r[key]) for r in group], 95)

for engine in ENGINES:
    group = [r for r in rows if r["engine"] == engine]
    assert len(group) == 15000
    assert {(int(r["round"]), r["case_id"]) for r in group} == {
        (i, case) for i in range(1, 1001) for case in expected
    }
    known = [r for r in group if r["case_id"] != "LM09"]
    unknown = [r for r in group if r["case_id"] == "LM09"]
    slowest = sorted(group, key=lambda r: float(r["client_ms"]))[-750:]
    print(engine, len(group), p95(group), p95(known), p95(unknown),
          p95(group, "api_latency_ms"), sum(r["case_id"] == "LM09" for r in slowest))
PY
```

## 5. Cách tái kiểm tra

Từ thư mục gốc, dùng đúng thư viện Python trong `src/decision-api/pyproject.toml`, Rust 1.89 và OPA 1.9.0. Lệnh cuối cần Decision API và ba engine đang chạy.

```bash
bash scripts/run-tests.sh
cargo test --locked --manifest-path src/cedar-service/Cargo.toml
cargo run --locked --manifest-path src/cedar-service/Cargo.toml -- --check
opa check --strict policies/opa
opa test policies/opa data/sample/data.json
python3 scripts/verification/verify_conformance.py --wait
```

Ma trận 48 dòng là kiểm tra bổ sung trong đợt rà soát này. Để tái hiện, lấy tích của người dùng, tài nguyên đúng loại và hai hành động từ dữ liệu chung. Gọi `/v1/authorize/compare` cho từng dòng, kiểm tra trạng thái, `allow` và `decision` từng engine với R1–R3 rồi đối chiếu tên luật qua audit. Bộ 15 ca chuẩn vẫn giữ nguyên.
