# Hiểu dự án: DACN & academic-zero-trust-authz-platform

Tài liệu này giúp người mới nắm nhanh cấu trúc, luồng chạy, nguồn dữ liệu và các điểm xung đột giữa hai codebase hiện có trong repo:
1. **DACN** (nhánh `fix/keycloak-health-token-cache`): hệ thống mẫu CTĐT (React + FastAPI + PostgreSQL + Keycloak + OPA + `cedarpy`).
2. **academic-zero-trust-authz-platform** (nhánh `origin/feat/moodle-cedar`): nền tảng so sánh 3 engine + tích hợp Moodle SSO (`auth_k6`) + Rust `cedar-service`.

> **Lưu ý:** Tài liệu được viết từ việc đọc trực tiếp cấu hình và mã nguồn; những phần chưa chạy thử hoặc chưa đọc sâu được ghi rõ **"chưa kiểm chứng"**.

---

## 1. Repo 1: DACN (`fix/keycloak-health-token-cache`)

### 1.1. Sơ đồ luồng một request

```mermaid
flowchart LR
  U["Người dùng / React FE (5173)"] -->|"1. Đăng nhập OIDC PKCE"| KC["Keycloak (8080)"]
  U -->|"2. Gửi request + Bearer JWT"| API["FastAPI API (8000)"]
  API -->|"3. Xác thực JWT & lấy subject (api/auth.py)"| KC
  API -->|"4. PEP kiểm tra tồn tại & gọi DecisionCore (api/pep.py)"| CORE["DecisionCore (api/decision_core.py)"]
  CORE -->|"5. Đọc facts động (api/facts.py)"| PG["PostgreSQL (5432)"]
  CORE -->|"6a. AUTH_ENGINE=opa"| OPA["OPA (8181)"]
  CORE -->|"6b. AUTH_ENGINE=cedar"| CEDAR["cedarpy nhúng trong Python"]
  CORE -->|"6c. AUTH_ENGINE=keycloak"| KC
  CORE -->|"7. Ghi audit log"| AUDIT["PostgreSQL + evidence/audit.jsonl (chưa kiểm chứng chi tiết db write)"]
```

### 1.2. Thư mục chính & Cổng dịch vụ

| Thư mục / Dịch vụ | Vai trò | Cổng mặc định |
| --- | --- | --- |
| `fe/` | Giao diện React + Vite (CTĐT, PEP tester, logs, benchmark) | `5173` |
| `api/` | Backend FastAPI, PEP, `DecisionCore`, 3 engine adapters | `8000` |
| `db/` | `schema.sql` và `seed.sql` cho PostgreSQL | `5432` |
| `keycloak` | Keycloak 26.0.0 (OIDC + UMA AuthZ, realm `k6-lab`) | `8080` |
| `opa` | Open Policy Agent 1.0.0 | `8181` |
| `policies/` | Luật phân quyền cho Keycloak, OPA, Cedar (`policies.cedar`) | — |
| `data/` | Dữ liệu mẫu | — |
| `runner/`, `scripts/`, `tests/` | Runner benchmark E2E, script vận hành, test Python | — |
| `evidence/` | Lưu log audit (`evidence/audit.jsonl`) và kết quả | — |

### 1.3. Dữ liệu lấy từ đâu?
- **Nguồn chính:** **PostgreSQL** (`db/schema.sql`, `db/seed.sql`).
- Khi quyết định phân quyền, `api/facts.py` (`fetch_facts`) truy vấn trực tiếp từ PostgreSQL (`app_user`, `user_khoa_phu`, `syllabus`, `course`, `course_instructor`, `enrollment`) để dựng `facts` động cho từng request.

---

## 2. Repo 2: academic-zero-trust-authz-platform (`origin/feat/moodle-cedar`)

### 2.1. Sơ đồ luồng một request (Moodle SSO + Decision API)

```mermaid
flowchart LR
  U["Người dùng / Trình duyệt"] -->|"1. Truy cập Moodle (8082 khi gộp / 8080 độc lập)"| MDL["Moodle 4.5.8 + auth_k6"]
  MDL -->|"2. OIDC + PKCE login"| KC["Keycloak 26.4.7 (8081 hoặc nội bộ)"]
  MDL -->|"3. Gọi kiểm tra quyền + Bearer JWT"| DAPI["Decision API FastAPI (8000 / 18000)"]
  DAPI -->|"4. Introspect token lấy username"| KC
  DAPI -->|"5a. Đánh giá tuần tự"| KC
  DAPI -->|"5b. Đánh giá tuần tự"| OPA["OPA 1.9.0 (8181)"]
  DAPI -->|"5c. Đánh giá tuần tự (HTTP)"| CEDAR["Cedar Rust Service (8182)"]
  DAPI -->|"6. Trả kết quả & ghi JSONL log"| MDL
```

### 2.2. Thư mục chính & Cổng dịch vụ

| Thư mục / Dịch vụ | Vai trò | Cổng mặc định |
| --- | --- | --- |
| `src/decision-api/` | FastAPI Unified Decision API (`IF-01`, `IF-05`) | `8000` (`18000` khi chạy `moodle-sso.sh`) |
| `src/cedar-service/` | Microservice Rust/Axum dùng `cedar-policy` v4 (`IF-04`) | `8182` |
| `src/moodle/auth/k6/` | Plugin Moodle `auth_k6` (OIDC + PKCE + PEP `course_access.php`) | — |
| `src/keycloak/themes/moodle/` | Theme đăng nhập Keycloak cho Moodle | — |
| `infrastructure/moodle/` | Compose + Nginx + Moodle + PG16 | `8080` (độc lập) / `18080` (`moodle-sso.sh`) |
| `infrastructure/keycloak/` | Compose + PG16 + script `render_realm.py` | `8081` |
| `infrastructure/opa/` | OPA `1.9.0-static` | `8181` |
| `data/` | Dữ liệu JSON/YAML (`data/sample/data.json`, `cases.yaml`, `data/moodle/`) | — |
| `policies/` | Luật Keycloak, OPA, Cedar | — |
| `scripts/`, `tests/` | Script kiểm chứng (`verify_conformance.py`, `moodle-sso.sh`...) & test | — |

### 2.3. Dữ liệu lấy từ đâu?
- **Nguồn chính:** **File JSON tĩnh** (`data/sample/data.json`, `data/moodle/*.json`).
- Cụ thể, `cedar-service` (`src/cedar-service/src/domain.rs`, `engine.rs`) đọc `data.json` **một lần lúc khởi động container**, chuyển thành Cedar entities tĩnh trong bộ nhớ.

---

## 3. Điểm khác nhau giữa hai repo

| Tiêu chí | DACN (`fix/keycloak-health-token-cache`) | academic-zero-trust-authz-platform (`origin/feat/moodle-cedar`) |
| --- | --- | --- |
| **Cedar** | Dùng thư viện Python **`cedarpy`** nhúng trực tiếp trong `api/engine_cedar.py`, dựng entities động từ `facts` của PostgreSQL mỗi request. | Dùng microservice **Rust/Axum (`cedar-service`)** với `cedar-policy` v4, load `data.json` tĩnh lúc khởi động. |
| **Cách lấy subject** | Giải mã/xác thực Bearer JWT qua `api/auth.py` (hoặc nhận `subject` trong mode runner/lab — *chi tiết `api/auth.py` chưa kiểm chứng sâu*). | Gọi Keycloak **token introspection** (`_make_moodle_verifier`) hoặc **userinfo** (`_make_keycloak_userinfo_verifier`), hoặc `body.subject` nếu bật `LAB_SUBJECT_MODE`. |
| **Audit log** | Ghi qua `api/audit.py` (PostgreSQL + `evidence/audit.jsonl` — *chi tiết ghi DB chưa kiểm chứng*). | Ghi file JSONL qua `src/decision-api/app/audit.py` và xuất báo cáo vào `reports/runs/`. |
| **Cách chạy** | `docker compose up -d --build` ở root (dựng PG, Keycloak, OPA, API, React FE). | `docker compose up -d --build` ở root cho 4 dịch vụ authz; hoặc `bash scripts/moodle-sso.sh up` cho Moodle + authz SSO. |

---

## 4. Danh sách chỗ hai bên xung đột (nếu gộp chung)

| Hạng mục | DACN | academic-zero-trust-authz-platform | Xung đột / Cần xử lý |
| --- | --- | --- | --- |
| **Cổng Keycloak vs Moodle** | Keycloak chiếm **`8080`** | Moodle độc lập chiếm **`8080`** (`18080` nếu chạy `moodle-sso.sh`), Keycloak chiếm **`8081`** | Trùng cổng `8080` nếu chạy mặc định cùng lúc. |
| **Cổng Decision API** | `api` chiếm **`8000`** | `decision-api` chiếm **`8000`** (`18000` trong `moodle-sso.sh`) | Trùng cổng `8000` nếu chạy cả hai API. |
| **Cổng OPA** | `opa` chiếm **`8181`** | `opa` chiếm **`8181`** | Trùng cổng `8181` nếu chạy 2 OPA. |
| **Tên endpoint** | `POST /authorize`, `POST /api/authorize` | `POST /v1/authorize`, `POST /v1/authorize/compare` | Plugin `auth_k6` của Moodle đang gọi `/v1/authorize/compare`, không gọi `/api/authorize`. |
| **Định dạng trả về** | `DecisionResponse` (`decision`, `reason`, `engine`, `latency_ms`, `end_to_end_ms`, `facts` — *model chi tiết trong `api/models.py` chưa kiểm chứng*) | `CompareResponse` (`auth_mode`, `subject`, `action`, `resource`, `consistent: true`, `results: {keycloak, opa, cedar}`) | `course_access.php` kiểm tra nghiêm ngặt cấu trúc `CompareResponse` (đủ 3 engine, `consistent === true`), sẽ trả HTTP `503` nếu nhận `DecisionResponse` của DACN. |
| **Dữ liệu Cedar** | Entities sinh động từ PostgreSQL | Entities nạp tĩnh từ `data.json` lúc boot | Nếu nối `api/engine_cedar.py` sang `cedar-service` mà không truyền `entities` trong request, dữ liệu sửa từ React FE/PostgreSQL sẽ không phản ánh sang Cedar. |
