# Hiểu dự án: Hệ thống phân quyền CTĐT & Moodle LMS (DACN)

Tài liệu này mô tả cấu trúc hợp nhất hiện tại sau khi gộp `cedar-service/` và `moodle/` vào repo `DACN` và xóa các thư mục trùng lặp cũ.

---

## 1. Luồng xử lý một yêu cầu

```mermaid
flowchart LR
  U["Người dùng / React FE (5173)"] -->|"1. OIDC + PKCE"| KC["Keycloak (8080)"]
  MDL["Moodle LMS (8082) + auth_k6"] -->|"1b. OIDC + PKCE"| KC
  U -->|"2. Bearer JWT"| API["FastAPI Decision API (8000)"]
  MDL -->|"2b. POST /api/authorize + Bearer JWT"| API
  API -->|"3. Xác thực JWT & PEP"| CORE["DecisionCore (api/decision_core.py)"]
  CORE -->|"4. Đọc facts động"| PG["PostgreSQL (5432)"]
  CORE -->|"5a. opa"| OPA["OPA (8181)"]
  CORE -->|"5b. cedar (http)"| CEDAR["cedar-service Rust (8182)"]
  CORE -->|"5c. keycloak"| KC
  CORE -->|"6. Ghi audit log"| AUDIT["PostgreSQL decision_log + logs/audit.jsonl"]
```

---

## 2. Thư mục chính & Cổng dịch vụ

| Thư mục / Dịch vụ | Vai trò | Cổng mặc định |
| --- | --- | --- |
| `fe/` | Giao diện React + Vite (CTĐT, PEP tester, logs, benchmark, quản trị lab) | `5173` |
| `api/` | Backend FastAPI, PEP, `DecisionCore`, 3 engine adapters (`opa`, `cedar`, `keycloak`) | `8000` |
| `cedar-service/` | Microservice Rust/Axum dùng `cedar-policy` v4 (`IF-04`), nhận `entities` động từ API (có fallback `cedarpy` embedded trong Python) | `8182` |
| `moodle/` | Moodle 4.5.8 + Nginx gateway + plugin `auth_k6` (OIDC + PEP `course_access.php`) | `8082` (qua `scripts/moodle.sh`) / `8080` (độc lập) |
| `db/` | `schema.sql`, `migrations/` và `seed.sql` cho PostgreSQL | `5432` |
| `policies/` | Luật phân quyền cho Keycloak (`realm-k6-lab.json`), OPA (`policy.rego`), Cedar (`policies.cedar`, `schema.cedarschema`) | — |
| `data/` | Dữ liệu chuẩn `data.json`, bộ ca `cases.yaml`, tham khảo `cedar_entities.json` | — |
| `runner/`, `scripts/`, `tests/` | Runner kiểm thử/đo P95 (`run_cases.py`, `run_e2e.py`, `benchmark.py`), `sync_keycloak.py`, `moodle.sh`, unit/NFR tests | — |
| `logs/` | Nhật ký JSONL runtime (`logs/audit.jsonl`, gitignore) | — |
| `evidence/` | Báo cáo kiểm thử, benchmark và bằng chứng nghiệm thu `FR-01..FR-08` | — |

---

## 3. Nguồn dữ liệu & Đồng bộ

- **Nguồn dữ liệu chính:** PostgreSQL (`db/schema.sql`, `db/seed.sql`).
- `api/facts.py` truy vấn PostgreSQL cho từng request để tạo `facts` (OPA) và `entities` động (`EngineCedar.build_entities` gửi tới `cedar-service` qua HTTP).
- `scripts/sync_keycloak.py` đồng bộ danh sách khóa học, giảng viên và ghi danh active sang Keycloak Authorization Services khi thay đổi ghi danh trong DB hoặc qua `POST /api/lab/enrollments`.
- `moodle/fixtures/data.json` dùng để seed khóa học/người dùng trong Moodle (`moodle/container/bootstrap/lab.php`), được đối chiếu khớp với `data/data.json` qua `moodle/tests/test_lab.py`.
