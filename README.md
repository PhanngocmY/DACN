# Hệ Thống Mẫu Phân Quyền Chi Tiết Cho CTĐT & LMS: Keycloak, OPA và Cedar

> **Đồ Án Chuyên Ngành (DACN)** — Hệ thống mẫu kiểm chứng và so sánh phân quyền chi tiết (Fine-Grained Authorization) theo mô hình Zero-Trust cho hai bài toán: **Quản lý Chương trình đào tạo (CTĐT)** và **Hệ thống quản lý học tập Moodle LMS**.
> Toàn bộ dữ liệu và tài khoản trong repo là **giả lập lab** (`NFR-01`). Không đưa mật khẩu/secret thật vào tài liệu; xem giá trị mẫu trong [`.env.example`](.env.example) và cấu hình cục bộ trong `.env`.

---

## 1. Giới Thiệu Bài Toán & Kiến Trúc Tổng Quan

Cùng một tập chính sách phân quyền trên tài nguyên **Đề cương (`syllabus`)** và **Khóa học (`course`)** được cài đặt và đối chiếu đồng thời trên **3 engine**:
- **Keycloak 26.0.0 (`keycloak`)**: Xác thực OIDC (Authorization Code + PKCE) và thẩm định quyền qua Keycloak Authorization Services (UMA Ticket Grant, `response_mode=decision`).
- **Open Policy Agent 1.0.0 (`opa`)**: Chính sách Rego ([`policies/opa/policy.rego`](policies/opa/policy.rego)) nhận dữ kiện `input.facts` từ PostgreSQL.
- **Cedar Policy v4 (`cedar`)**: Microservice Rust/Axum ([`cedar-service/`](cedar-service/src/main.rs), `cedar-policy` v4) kiểm tra theo schema ([`policies/cedar/schema.cedarschema`](policies/cedar/schema.cedarschema)) và tập luật ([`policies/cedar/policies.cedar`](policies/cedar/policies.cedar)) với `entities` sinh động từ PostgreSQL (kèm chế độ `cedarpy` embedded dự phòng trong Python).

Các thành phần trong stack chính ([`docker-compose.yml`](docker-compose.yml)) và stack Moodle tích hợp ([`moodle/`](moodle/docker-compose.yml)):
- **Moodle 4.5.8 (`moodle` + `gateway`)**: LMS tích hợp plugin [`auth_k6`](moodle/auth_k6/auth.php) làm OIDC SSO và Policy Enforcement Point (PEP) chặn truy cập khóa học trước khi vào trang Moodle.
- **FastAPI Decision API (`api`)**: Lớp xác thực Bearer JWT (`RS256` qua JWKS của Keycloak), PEP cho ứng dụng CTĐT, `DecisionCore` gọi đúng **1 engine** (`AUTH_ENGINE` hoặc header `X-Auth-Engine` khi `LAB_MODE=true`), và ghi nhật ký kiểm toán vào PostgreSQL + `logs/audit.jsonl`.
- **PostgreSQL 16 (`postgres`)**: Nguồn dữ liệu duy nhất cho nghiệp vụ CTĐT, ghi danh khóa học, nhật ký quyết định (`decision_log`) và kết quả đo hiệu năng (`benchmark_run`).
- **React + Vite FE (`fe`)**: Giao diện web mẫu đăng nhập OIDC PKCE qua `keycloak-js`, xem/sửa đề cương & khóa học, xem nhật ký, xem độ trễ P95 và quản trị ghi danh lab.

---

## 2. Yêu Cầu Môi Trường (`NFR-03`)

- **Hệ điều hành:** Linux (Ubuntu 22.04+ khuyến nghị).
- **Tài nguyên khuyến nghị:**
  - Chạy đầy đủ cả stack chính + Moodle: **$\ge$ 4 vCPU, $\ge$ 8 GB RAM**.
  - Máy cấu hình thấp (đã thử nghiệm trên VM **2 vCPU, 2.6 GB RAM**): cần build `cedar-service` riêng trước khi bật các dịch vụ khác và tắt `fe`/Moodle khi đo P95 (xem Mục 4).
- **Công cụ:** Git, Docker Engine và Docker Compose plugin (`docker compose`). *(Không cần cài Rust, OPA, Node.js hay PostgreSQL trực tiếp trên máy host khi chạy qua Docker.)*

---

## 3. Hướng Dẫn Khởi Chạy Từng Bước

### Bước 1: Tạo tệp cấu hình `.env`

```bash
cp .env.example .env && sed -i "s/^UID=.*/UID=$(id -u)/; s/^GID=.*/GID=$(id -g)/" .env
```

*(Nếu chạy cùng máy với Moodle ngoài hoặc đổi cổng mặc định, sửa `KEYCLOAK_PORT`, `KEYCLOAK_PUBLIC_URL`, `API_PORT`, `FE_PORT`, `OPA_PORT`, `CEDAR_PORT`, `POSTGRES_PORT` trong `.env` trước khi khởi động.)*

### Bước 2: Khởi chạy toàn bộ stack chính (6 dịch vụ)

```bash
docker compose up -d --build
```

*(Nếu trước đó từng dựng container Keycloak cũ và cần nạp lại realm [`policies/keycloak/realm-k6-lab.json`](policies/keycloak/realm-k6-lab.json), chạy `docker compose down -v && docker compose up -d --build`.)*

### Bước 3: Áp dụng migration DB (chỉ cần nếu giữ volume PostgreSQL cũ)

Nếu dùng volume PostgreSQL đã khởi tạo trước bản cập nhật `decision_log` cho phép giá trị `'error'`, chạy một lần:

```bash
docker compose exec -T postgres psql -U k6_user -d k6_authz < db/migrations/001_decision_log_allow_error.sql
```

### Bước 4: Khởi chạy Moodle LMS Lab (tùy chọn, cổng `8082`)

Stack Moodle sử dụng [`moodle/docker-compose.yml`](moodle/docker-compose.yml) kết hợp override [`moodle/docker-compose.dacn.yml`](moodle/docker-compose.dacn.yml) thông qua script [`scripts/moodle.sh`](scripts/moodle.sh) (hoặc chạy độc lập qua [`moodle/manage.sh`](moodle/manage.sh) trên cổng `8080`):

1. Sinh cấu hình `.env` cho Moodle (chỉ chạy lần đầu, tạo mật khẩu ngẫu nhiên vào `moodle/.env`):
   ```bash
   bash scripts/moodle.sh configure
   ```
2. Khởi chạy stack Moodle nối chung mạng `dacn_default` với stack chính:
   ```bash
   bash scripts/moodle.sh up
   ```
3. Seed dữ liệu khóa học, tài khoản SSO và kích hoạt plugin `auth_k6`:
   ```bash
   bash scripts/moodle.sh seed
   ```
4. Xem trạng thái / log / dừng stack Moodle:
   ```bash
   bash scripts/moodle.sh ps
   bash scripts/moodle.sh logs
   bash scripts/moodle.sh down
   ```

*(Lưu ý: bước `moodle.sh up` build Moodle từ mã nguồn `v4.5.8` và tải gói ngôn ngữ tiếng Việt; thao tác build/seed Moodle đầy đủ trong phiên rà soát cấu trúc mới nhất ở trạng thái **chưa kiểm chứng** do không có quyền truy cập Docker daemon trong sandbox.)*

---

## 4. Hướng Dẫn Cho Máy Cấu Hình Thấp (2 vCPU, 2.6 GB RAM)

Biên dịch `cedar-policy` v4 bằng Rust tốn nhiều RAM; trên máy yếu nên tách bước build và chạy:

1. Tạm dừng dịch vụ nặng nếu đang chạy rồi build riêng `cedar-service`:
   ```bash
   docker compose stop keycloak fe 2>/dev/null || true && docker compose build cedar-service
   ```
2. Khởi động các dịch vụ lõi và chờ healthy:
   ```bash
   docker compose up -d --wait postgres keycloak opa cedar-service api
   ```
3. Chỉ bật FE khi cần kiểm tra giao diện:
   ```bash
   docker compose up -d fe
   ```
4. Khi chạy đo độ trễ P95 (`runner/benchmark.py`), tắt FE và Moodle để tránh tranh chấp CPU/RAM:
   ```bash
   docker compose stop fe && bash scripts/moodle.sh down 2>/dev/null || true
   ```

---

## 5. Bảng Cổng & Dịch Vụ Mặc Định

| Dịch vụ / Thành phần | Tên service Compose | Cổng mặc định (Host) | Địa chỉ truy cập / Ghi chú |
| --- | --- | --- | --- |
| React FE | `fe` | `5173` (`FE_PORT`) | `http://localhost:5173` |
| FastAPI Decision API | `api` | `8000` (`API_PORT`) | `http://localhost:8000` (`/health`, `/docs`, `/authorize`, `/api/authorize`) |
| Keycloak Lab (`k6-lab`) | `keycloak` | `8080` (`KEYCLOAK_PORT`) | `http://localhost:8080` (tài khoản admin xem `.env`/`.env.example`) |
| OPA Server | `opa` | `8181` (`OPA_PORT`) | `http://localhost:8181` (`OPA_URL` nội bộ `http://opa:8181/v1/data/authz/allow`) |
| Rust Cedar Service | `cedar-service` | `8182` (`CEDAR_PORT`, `127.0.0.1`) | `http://127.0.0.1:8182` (`/health`, `/v1/authorize`) |
| PostgreSQL (CTĐT & AuthZ) | `postgres` | `5432` (`POSTGRES_PORT`) | `localhost:5432` (DB `k6_authz`) |
| Moodle Gateway (tích hợp DACN) | `gateway` (trong `moodle/`) | `8082` (`!override` ở `docker-compose.dacn.yml`) | `http://localhost:8082` (chạy độc lập qua `moodle/manage.sh` dùng `MOODLE_PORT=8080`) |

---

## 6. Danh Sách Tài Khoản Lab Giả Lập

Toàn bộ tài khoản được định nghĩa trong [`data/data.json`](data/data.json), [`db/seed.sql`](db/seed.sql) và [`policies/keycloak/realm-k6-lab.json`](policies/keycloak/realm-k6-lab.json). **Mật khẩu demo xem tại `LAB_DEMO_PASSWORD` trong [`.env.example`](.env.example) / `.env`** (không lưu mật khẩu thật trong tài liệu):

| Username | Vai trò (`role`) | Khoa chính (`khoa`) | Khoa phụ (`khoa_phu`) | Ghi chú phạm vi phân quyền |
| --- | --- | --- | --- | --- |
| `gv_cntt_01` | `giang_vien` | `CNTT` | — | Phụ trách `LMS-ATTT01`; xem/sửa `DC-CNTT-001` |
| `gv_toan_01` | `giang_vien` | `TOAN` | — | Phụ trách `LMS-GT01`; xem/sửa `DC-TOAN-001` |
| `gv_kiem_2khoa` | `giang_vien` | `CNTT` | `TOAN` | Ca biên `CT06`: chỉ sửa đề cương khoa chính (`CNTT`), bị từ chối ở `DC-TOAN-001` |
| `sv_01` | `sinh_vien` | `CNTT` | — | Ghi danh `active` vào `LMS-ATTT01` |
| `sv_02` | `sinh_vien` | `CNTT` | — | Ghi danh `active` vào `LMS-GT01`; chưa ghi danh `LMS-ATTT01` |
| `sv_huy` | `sinh_vien` | `CNTT` | — | Trạng thái `cancelled` ở `LMS-ATTT01` (ca biên `LM03`: bị từ chối) |
| `khach_la` | *(không tồn tại)* | — | — | Ca biên `LM09`: chủ thể không có trong hệ thống (`deny` / `401` E2E) |

---

## 7. Kiểm Thử & Đo Hiệu Năng

### 7.1. Kiểm thử hồi quy `run_cases.py` (`FR-06`)

Chạy 15 ca dùng chung (hoặc 23 ca khi thêm `--include-extended`) qua `POST /authorize` cho cả 3 engine (timeout mỗi request `50s` > `KEYCLOAK_TIMEOUT=45s`, hiển thị `err_503` khi engine lỗi):

```bash
docker compose exec api python runner/run_cases.py
```

Hoặc chạy đủ 23 ca:

```bash
docker compose exec api python runner/run_cases.py --include-extended
```

### 7.2. Kiểm thử đầu-cuối E2E với JWT thật (`FR-01..FR-06`)

Lấy Bearer JWT thật từ Keycloak cho từng user và gọi các endpoint ứng dụng `/api/syllabi/{id}`, `/api/courses/{id}` kèm nhóm ca `401`:

```bash
docker compose exec api python runner/run_e2e.py
```

*(Lưu ý: chưa kiểm chứng lại `run_e2e.py` sau đợt sửa gần nhất.)*

### 7.3. Đo độ trễ hiệu năng P95 (`FR-08`)

Đầu vào lấy từ [`data/cases.yaml`](data/cases.yaml) (`15` ca cốt lõi). Script `runner/benchmark.py` tự động **loại ca `khach_la` (`LM09`)** khỏi vòng đo của **cả 3 engine** (còn **14 ca hợp lệ**), thực hiện `warmup = 100` lần và lặp chính thức `N = 1000` lần mỗi engine, đồng thời loại bỏ mẫu lỗi (`err_*` / `decision == "error"`) và mẫu `<= 0 ms` trước khi tính `p50/p90/p95`, ghi rõ số mẫu bị loại vào bảng `benchmark_run` và tệp [`evidence/ket_qua_do_do_tre_p95.md`](evidence/ket_qua_do_do_tre_p95.md):

```bash
docker compose exec api python runner/benchmark.py
```

### 7.4. Kiểm thử đơn vị Python (`pytest` & `unittest`)

- Unit test API/Runner/NFR trong container `api` *(chưa kiểm chứng trong sandbox do thiếu quyền Docker socket)*:
  ```bash
  docker compose exec api pytest -v tests/
  ```
- Unit test cấu hình và fixture Moodle trên máy host:
  ```bash
  python3 -m unittest discover -s moodle/tests -v
  ```

### 7.5. Kiểm thử Rust `cedar-service` (`cargo test`)

Chạy trong container Rust `1.89-bookworm` khớp với `rust-version = "1.89"` trong [`cedar-service/Cargo.toml`](cedar-service/Cargo.toml) *(chưa kiểm chứng trong sandbox do thiếu quyền Docker socket)*:

```bash
docker run --rm -v "$PWD":/work -w /work/cedar-service rust:1.89-bookworm cargo test
```

### 7.6. Đồng bộ thủ công DB → Keycloak

Khi sửa trực tiếp bảng `enrollment` trong PostgreSQL (ngoài giao diện Quản trị Lab):

```bash
docker compose exec api python scripts/sync_keycloak.py
```

---

## 8. Cấu Trúc Thư Mục

- [`fe/`](fe/src/App.jsx): Giao diện React + Vite (OIDC Code + PKCE với `keycloak-js`, xem/sửa Đề cương & Môn học, Nhật ký, Hiệu năng P95, Quản trị Lab).
- [`api/`](api/main.py): FastAPI Backend (`auth.py`, `pep.py`, `decision_core.py`, `facts.py`, `reason_helper.py`, `audit.py`, `db.py`, `routers/`, và 3 engine adapters).
- [`cedar-service/`](cedar-service/src/main.rs): Microservice Rust/Axum chạy `cedar-policy` v4 (`IF-04`, cổng `8182`) nhận `entities` động từ API.
- [`moodle/`](moodle/docker-compose.yml): Stack Moodle 4.5.8 (`8082` qua `docker-compose.dacn.yml`), plugin `auth_k6/`, `manage.sh` và `tests/test_lab.py`.
- [`db/`](db/schema.sql): Lược đồ PostgreSQL 9 bảng (`schema.sql`), migration (`migrations/`) và dữ liệu seed idempotent (`seed.sql`).
- [`policies/`](policies/opa/policy.rego): Chính sách OPA (`opa/policy.rego`), Cedar (`cedar/policies.cedar`, `cedar/schema.cedarschema`), Keycloak realm (`keycloak/realm-k6-lab.json`).
- [`data/`](data/cases.yaml): Dữ liệu nguồn tham chiếu (`data.json`), tập ca duy nhất (`cases.yaml`) và `cedar_entities.json` (tham khảo).
- [`scripts/`](scripts/moodle.sh): `sync_keycloak.py` đồng bộ DB sang Keycloak Admin API và `moodle.sh` điều khiển stack Moodle tích hợp.
- [`runner/`](runner/run_cases.py): `run_cases.py`, `run_e2e.py`, `benchmark.py`.
- [`tests/`](tests/test_api_and_runner.py): Kiểm thử tự động (`test_nfr.py`, `test_api_and_runner.py`).
- [`docs/`](docs/architecture.md): Tài liệu kiến trúc (`architecture.md`), luồng xác thực (`auth-flow.md`), tổng quan (`HIEU_DU_AN.md`), hợp đồng (`thiet_ke.md`, `HOP_DONG_AUTHORIZE.md`) và ma trận truy vết (`truy_vet.csv`).
- `logs/`: Nhật ký JSONL runtime (`logs/audit.jsonl`, đã gitignore).
- [`evidence/`](evidence/nghiem_thu.md): Báo cáo kiểm thử, benchmark và bằng chứng nghiệm thu (`FR-01..FR-08`).

---

## 9. Giới Hạn Đã Biết

- **Giới hạn body `16 KB` của `cedar-service`:** [`cedar-service/src/main.rs`](cedar-service/src/main.rs#L55) đặt `DefaultBodyLimit::max(16 * 1024)` cho `POST /v1/authorize`. Giới hạn này đủ cho dữ liệu lab hiện tại (6 user, 2 đề cương, 2 khóa học), nhưng nếu mở rộng lên hàng trăm sinh viên ghi danh trong một khóa học thì JSON `entities` động gửi từ API có thể vượt 16 KB (trả `413`); cần nâng hằng số này nếu seed dữ liệu lớn.
- **Chế độ `cedarpy` embedded dự phòng:** [`api/engine_cedar.py`](api/engine_cedar.py) vẫn giữ `cedarpy>=4.0.0` (`CEDAR_BACKEND=embedded`) làm phương án dự phòng khi chạy API đơn lẻ không có container `cedar-service` và để đối chiếu độ trễ; mặc định trong [`docker-compose.yml`](docker-compose.yml) là `CEDAR_BACKEND=http` gọi tới `cedar-service`.
- **Máy cấu hình thấp:** Build `cedar-service` (biên dịch Rust) và khởi động đồng thời Moodle + Keycloak + PostgreSQL trên máy 2 vCPU / 2.6 GB RAM có thể gây thiếu RAM (OOM) hoặc làm Keycloak phản hồi chậm ở lần gọi đầu; cần build `cedar-service` riêng trước và tắt dịch vụ không dùng khi chạy `benchmark.py`.
- **Lưu trạng thái `AUTH_ENGINE` runtime:** `POST /api/lab/engine` lưu engine đang chọn trong biến nhớ `_active_engine` của process `api` (`api/pep.py`); nếu restart container `api`, giá trị quay lại mặc định `AUTH_ENGINE` trong `.env`.
