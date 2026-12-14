# Bảng Nghiệm Thu Hệ Thống Mẫu CTĐT & LMS Moodle (HD Mục 11 & Đặc Tả K6)
## So Sánh Phân Quyền Chi Tiết: Keycloak, OPA và Cedar

| STT | Tiêu chí nghiệm thu | Yêu cầu | Tệp / Bằng chứng kiểm tra | Trạng thái |
|---|---|---|---|---|
| 1 | Môi trường tái lập sạch (6 service chính + stack Moodle tích hợp) | NFR-03 | `docker-compose.yml`, `Dockerfile`, `cedar-service/Dockerfile`, `fe/Dockerfile`, `moodle/docker-compose.yml`, `moodle/docker-compose.dacn.yml`, `README.md` | Hoàn tất cấu hình; `moodle/tests/test_lab.py` đạt 10/10 |
| 2 | Nguồn dữ liệu duy nhất PostgreSQL & `cases.yaml` | NFR-02 | `db/schema.sql`, `db/seed.sql`, `data/cases.yaml`, `moodle/fixtures/data.json` | Hoàn thành (đối khớp tự động qua `test_lab.py`) |
| 3 | Bảo mật lab, không dùng tài khoản Moodle/Trường | NFR-01 | `.env.example`, `tests/test_nfr.py`, `moodle/tests/test_lab.py` | Hoàn thành |
| 4 | Không rò rỉ dữ liệu người khác khi từ chối | NFR-04 | `api/reason_helper.py`, `tests/test_nfr.py` | Hoàn thành |
| 5 | Giao diện API chuẩn & tích hợp Moodle `auth_k6` PEP (fail-closed 401/403/503) | IF-01 | `api/main.py`, `moodle/auth_k6/classes/course_access.php`, `docs/HOP_DONG_AUTHORIZE.md`, `docs/thiet_ke.md` | Hoàn thành |
| 6 | Xác thực OIDC PKCE + PEP ứng dụng CTĐT & Moodle | IF-02, IF-05 | `api/auth.py`, `api/pep.py`, `moodle/auth_k6/auth.php`, `fe/` | Hoàn thành |
| 7 | Đồng bộ DB sang 3 engine (OPA hướng A, `cedar-service` động, KC Sync) | IF-02..IF-04 | `api/facts.py`, `cedar-service/src/main.rs`, `scripts/sync_keycloak.py` | Hoàn thành |
| 8 | Hồi quy 15 ca + E2E với JWT thật | FR-01..FR-06 | `evidence/ket_qua_kiem_thu.md` (15/15 khớp ngày 16/11/2026), `runner/run_cases.py`, `runner/run_e2e.py` | Đạt 15/15 (bản 16/11); chờ chạy lại E2E trên stack hợp nhất |
| 9 | Nhật ký kiểm toán đủ 8 trường + mốc A/B/C + trạng thái `error` | FR-07, DR-04 | `api/audit.py`, `db/migrations/001_decision_log_allow_error.sql`, `evidence/FR-07/audit_45_cases.jsonl` (45 dòng), `logs/audit.jsonl`, `tests/test_api_and_runner.py` | Hoàn thành |
| 10 | Đo độ trễ p95 công bằng cho (A) và (B) | FR-08 | `evidence/ket_qua_do_do_tre_p95.md` (Warm-up 100, N=1000 ngày 16/11 với `cedarpy`), `runner/benchmark.py` (đã loại `LM09`/`error`/`<=0`) | Có số đo 16/11 (`cedarpy`); chờ đo lại với `cedar-service` HTTP |
| 11 | Ma trận truy vết yêu cầu & tài liệu kiến trúc | HD mục 11 | `docs/truy_vet.csv`, `docs/architecture.md`, `docs/auth-flow.md` | Đã cập nhật đồng bộ mã nguồn |
