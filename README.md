# Hệ Thống Mẫu Phân Quyền Chi Tiết Cho CTĐT & LMS: Keycloak, OPA và Cedar

> **Đồ Án Chuyên Ngành** — Hệ thống mẫu CTĐT hoàn chỉnh (`FE React + BE FastAPI + PostgreSQL + Keycloak OIDC/AuthZ + OPA + Cedar`) phục vụ so sánh tính đúng đắn, khả năng biểu diễn, nhật ký quyết định và độ trễ p95 trên cùng một tập ca chuẩn.
> Toàn bộ dữ liệu là **giả lập lab**. Không dùng tài khoản Moodle thật hay Keycloak vận hành của Trường (`NFR-01`).

---

## 1. Yêu Cầu Môi Trường (`NFR-03`)
* **Hệ điều hành:** Linux (Ubuntu 22.04+ khuyến nghị)
* **RAM:** $\ge$ 8 GB
* **Công cụ:** Git, Docker Engine, Docker Compose plugin.
*(Không cần cài OPA, Cedar CLI, Node.js hay PostgreSQL trực tiếp trên máy chủ host).*

---

## 2. Khởi Động Nhanh Trên Máy Sạch (Clean-Machine Run)

### Bước 1: Tạo tệp cấu hình `.env`
```bash
cp .env.example .env
# Ghi đè UID/GID hiện tại để Docker ghi file evidence không bị quyền root:
sed -i "s/^UID=.*/UID=$(id -u)/; s/^GID=.*/GID=$(id -g)/" .env
```
*(Nếu chạy cùng máy với Moodle LMS trên cổng `8080`, hãy đổi `KEYCLOAK_PORT` và `KEYCLOAK_PUBLIC_URL` trong `.env` trước khi khởi động).*

### Bước 2: Khởi chạy toàn bộ 5 dịch vụ
*(Lưu ý: Nếu trước đó từng dựng container Keycloak cũ, hãy chạy `docker compose down -v` trước để Keycloak import lại bản realm mới `k6-demo-app` + User Profile).*
```bash
docker compose up -d --build
```
Các địa chỉ truy cập mặc định:
* **Frontend (Web CTĐT mẫu):** `http://localhost:5173`
* **Backend API (FastAPI):** `http://localhost:8000` (`/health`, `/docs`)
* **Keycloak Lab (`k6-lab`):** `http://localhost:8080` (Admin: `admin` / `admin`)
* **OPA Server:** `http://localhost:8181`
* **PostgreSQL:** `localhost:5432` (DB `k6_authz`)

---

## 3. Bộ Kiểm Thử & Đo Hiệu Năng

### Bước 3: Kiểm thử hồi quy 15 ca dùng chung (`FR-06`)
```bash
docker compose exec api python runner/run_cases.py
# Hoặc chạy cả 15 ca gốc + 8 ca mở rộng (23 ca):
docker compose exec api python runner/run_cases.py --include-extended
```

### Bước 4: Kiểm thử đầu-cuối (E2E) đăng nhập JWT thật (`FR-01..FR-06`)
```bash
docker compose exec api python runner/run_e2e.py
```
*Kiểm tra toàn bộ `23` ca phân quyền (HTTP `200`/`403`/`401`) và nhóm ca lỗi xác thực `401` (`AU01..AU03`), xuất báo cáo vào `evidence/FR-06/ket_qua_e2e.md`.*

### Bước 5: Đo độ trễ hiệu năng P95 cho Mốc (A) và (B) (`FR-08`)
```bash
docker compose exec api python runner/benchmark.py
```
*Tham số:* Warm-up `100` lần, lặp chính thức `N = 1000` lần mỗi engine. Lưu kết quả vào bảng `benchmark_run` (hiển thị ngay trên FE) và tệp `evidence/ket_qua_do_do_tre_p95.md`.

### Bước 6: Kiểm thử tự động NFR (`NFR-01`, `NFR-02`, `NFR-04`)
```bash
docker compose exec api pytest -v tests/test_nfr.py
```

### Bước 7: Đồng bộ thủ công DB → Keycloak (khi sửa ghi danh trực tiếp trong DB)
```bash
docker compose exec api python scripts/sync_keycloak.py
```

### Dọn dẹp môi trường
```bash
docker compose down -v
```

---

## 4. Cấu Trúc Thư Mục
* `fe/`: Giao diện React + Vite (OIDC Code + PKCE với `keycloak-js`, xem/sửa Đề cương & Môn học, Kiểm thử PEP, Nhật ký `IF-05`, Hiệu năng P95, Quản trị ghi danh lab).
* `api/`: FastAPI Backend (`auth.py`, `pep.py`, `decision_core.py`, `facts.py`, `reason_helper.py`, `audit.py`, `db.py`, các `routers/` và 3 engine adapters).
* `cedar-service/`: Microservice Rust/Axum chạy `cedar-policy` v4 (`IF-04`, cổng `8182`) nhận `entities` động từ API.
* `moodle/`: Stack Moodle LMS (`8082`, qua `docker-compose.yml` + `docker-compose.dacn.yml`), plugin `auth_k6/` (OIDC + PEP `course_access`), `manage.sh` và `tests/test_lab.py`.
* `db/`: Lược đồ PostgreSQL 9 bảng (`schema.sql`), migration (`migrations/`) và dữ liệu seed idempotent (`seed.sql`).
* `policies/`: Chính sách OPA hướng A (`opa/policy.rego`), Cedar (`cedar/policies.cedar`, `cedar/schema.cedarschema`), Keycloak realm (`keycloak/realm-k6-lab.json`).
* `data/`: Dữ liệu nguồn tham chiếu (`data.json`), tập ca duy nhất (`cases.yaml`) và `cedar_entities.json` (tham khảo).
* `scripts/`: `sync_keycloak.py` đồng bộ DB sang Keycloak Admin API và `moodle.sh` điều khiển stack Moodle tích hợp.
* `runner/`: `run_cases.py`, `run_e2e.py`, `benchmark.py`.
* `tests/`: Kiểm thử tự động (`test_nfr.py`, `test_api_and_runner.py`).
* `docs/`: Tài liệu kiến trúc (`HIEU_DU_AN.md`), thiết kế hợp đồng (`thiet_ke.md`, `HOP_DONG_AUTHORIZE.md`) và ma trận truy vết (`truy_vet.csv`).
* `logs/`: Nhật ký JSONL runtime (`audit.jsonl`, không commit vào git).
* `evidence/`: Báo cáo kiểm thử, benchmark và bằng chứng nghiệm thu (`FR-01..FR-08`, `nghiem_thu.md`).

---

## Chạy trên máy cấu hình thấp (2 vCPU, 2.6 GB RAM)

1. **Build `cedar-service` riêng trước** (tránh OOM khi biên dịch Rust `cedar-policy` v4 cùng lúc với các dịch vụ khác):
   ```bash
   docker compose stop keycloak fe 2>/dev/null || true
   docker compose build cedar-service
   ```
2. **Khởi động các dịch vụ lõi:**
   ```bash
   docker compose up -d --wait postgres keycloak opa cedar-service api
   ```
3. **Bật FE khi cần kiểm tra giao diện:**
   ```bash
   docker compose up -d fe
   ```

## Cách đo độ trễ p95 (`FR-08`)

- **Đầu vào:** Lấy từ `cases.yaml` (15 ca chuẩn), lặp lại để đạt đủ **`N = 1000` mẫu đo** sau **`100` lần warm-up**.
- **Điều kiện đo:** Tắt Moodle và FE (`docker compose stop fe`) để tránh tranh chấp CPU/RAM trên VM yếu.
- **Lọc dữ liệu:** Loại bỏ các mẫu lỗi (`err_503` / `decision == "error"`) và mẫu `0 ms` bất thường trước khi tính p50/p95/p99.
- **Báo cáo:** Ghi rõ cấu hình máy (CPU, RAM, OS, phiên bản Docker) vào báo cáo kết quả.
- **Giới hạn payload `cedar-service`:** `cedar-service/src/main.rs` đặt `DefaultBodyLimit::max(16 * 1024)` (16 KB) cho `/v1/authorize`; đủ cho dữ liệu lab hiện tại, nhưng cần nâng giới hạn này nếu seed hàng trăm sinh viên trong một khóa học.
