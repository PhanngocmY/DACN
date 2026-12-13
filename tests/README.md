# Kiểm thử trên máy phát triển

Chạy từ thư mục gốc bằng `bash scripts/run-tests.sh`. Lệnh kiểm tra cấu hình Compose và tự tìm tất cả các tệp `test_*.py` trong thư mục này.

| Phần cần kiểm tra | Bộ kiểm thử |
| --- | --- |
| Decision API, audit và lý do từ chối | [test_decision_api.py](test_decision_api.py) |
| Chính sách Keycloak, OPA, Cedar và bộ ca chung | [test_policy_conformance.py](test_policy_conformance.py) |
| Compose, đường dẫn, mạng và tạo realm | [test_infrastructure.py](test_infrastructure.py) |
| Cấu hình Moodle, Dockerfile và dữ liệu học tập | [test_moodle_lab.py](test_moodle_lab.py) |
| OIDC, kiểm tra quyền và nhật ký Moodle | [test_moodle_sso.py](test_moodle_sso.py) |
| Liên kết, Git, ma trận truy vết và mã kiểm tra bằng chứng | [test_repository_layout.py](test_repository_layout.py) |

[Hướng dẫn kiểm thử](../docs/verification/testing-guide.md) giải thích cách chạy thêm Rust, Rego và [các bài kiểm tra HTTP trên dịch vụ đang chạy](../scripts/verification/README.md).
