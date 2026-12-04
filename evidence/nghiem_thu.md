# Bảng Nghiệm Thu Hệ Thống Mẫu CTĐT (HD Mục 11 & Đặc Tả K6)
## So Sánh Phân Quyền Chi Tiết: Keycloak, OPA và Cedar

| STT | Tiêu chí nghiệm thu | Yêu cầu | Tệp / Bằng chứng kiểm tra | Trạng thái |
|---|---|---|---|---|
| 1 | Môi trường tái lập sạch (5 service) | NFR-03 | `docker-compose.yml`, `Dockerfile`, `fe/Dockerfile`, `README.md` | Sẵn sàng chạy kiểm chứng |
| 2 | Nguồn dữ liệu duy nhất PostgreSQL & `cases.yaml` | NFR-02 | `db/schema.sql`, `db/seed.sql`, `data/cases.yaml` | Hoàn thành |
| 3 | Bảo mật lab, không dùng tài khoản Moodle/Trường | NFR-01 | `.env.example`, `tests/test_nfr.py` | Đã kiểm tra tự động |
| 4 | Không rò rỉ dữ liệu người khác khi từ chối | NFR-04 | `api/reason_helper.py`, `tests/test_nfr.py` | Đã kiểm tra tự động |
| 5 | Giao diện API chuẩn & hợp đồng tích hợp LMS | IF-01 | `api/main.py` (`/authorize`, `/api/authorize`), `docs/thiet_ke.md` | Hoàn thành |
| 6 | Xác thực OIDC PKCE + PEP ứng dụng (401/403/404/200) | IF-02, IF-05 | `api/auth.py`, `api/pep.py`, `fe/` | Hoàn thành (FE build OK) |
| 7 | Đồng bộ DB sang 3 engine (OPA hướng A, Cedar động, KC Sync) | IF-02..IF-04 | `api/facts.py`, `scripts/sync_keycloak.py` | Hoàn thành |
| 8 | Hồi quy 15 ca + E2E với JWT thật | FR-01..FR-06 | `runner/run_cases.py`, `runner/run_e2e.py` | Chờ chạy trên Docker |
| 9 | Nhật ký kiểm toán đủ 8 trường + mốc A/B/C | FR-07, DR-04 | `api/audit.py`, `decision_log`, `evidence/audit.jsonl` | Hoàn thành |
| 10 | Đo độ trễ p95 công bằng cho (A) và (B) | FR-08 | `runner/benchmark.py` (Warm-up 100, N=1000) | Chờ chạy trên Docker |
| 11 | Ma trận truy vết yêu cầu | HD mục 11 | `docs/truy_vet.csv` | Hoàn thành |
