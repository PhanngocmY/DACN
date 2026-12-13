# Academic Zero-Trust Authorization Platform

Lab của nhóm 6 so sánh **Keycloak Authorization Services, OPA và Cedar** trên hai nghiệp vụ là quản lý đề cương theo Khoa và truy cập khóa học theo ghi danh hoặc phân công. Cả ba dùng [15 ca kiểm thử chung](data/sample/cases.yaml) theo [SRS và HD](docs/specifications/originals/README.md).

## Chọn môi trường

| Mục tiêu | Lệnh từ thư mục gốc | Điểm truy cập mặc định |
| --- | --- | --- |
| Dùng Moodle với Keycloak | `bash scripts/moodle-sso.sh up` | [Đăng nhập](http://127.0.0.1:18080/login/index.php) · [Tài khoản và quản trị](docs/guides/accounts.md) |
| Kiểm thử và đo ba công cụ | [Dựng hệ thống phân quyền](#quick-start) | Decision API tại `127.0.0.1:8000` |
| Chạy Moodle độc lập | [Hướng dẫn Moodle độc lập](docs/guides/moodle-lab.md) | `MOODLE_URL` trong `infrastructure/moodle/.env`, mặc định cổng 8080 |
| Kiểm tra thay đổi trước khi triển khai | `bash scripts/evaluate.sh --host-only` | Chạy trên máy phát triển, không cần khởi động container |

## Tìm tệp theo công việc

| Thư mục | Nội dung |
| --- | --- |
| [data/](data/README.md) | [Người dùng, đề cương và khóa học](data/sample/data.json) · [Dữ liệu Moodle](data/moodle/) · [Mẫu từ ZIP](data/examples/README.md) |
| [policies/](policies/README.md) | [Keycloak](policies/keycloak/) · [OPA](policies/opa/) · [Cedar](policies/cedar/) |
| [src/](src/README.md) | Decision API, dịch vụ Cedar, plugin Moodle và giao diện đăng nhập Keycloak |
| [infrastructure/](infrastructure/README.md) | Compose, DB, Dockerfile và cấu hình của từng dịch vụ. [Cấu hình Keycloak](infrastructure/keycloak/config/) · [Cấu hình Moodle](infrastructure/moodle/config/) |
| [scripts/](scripts/README.md) | Lệnh vận hành, kiểm tra, benchmark và xuất kết quả |
| [tests/](tests/README.md) | Kiểm thử Python cho API, luật, hạ tầng, Moodle và liên kết tài liệu |
| [docs/](docs/README.md) | [Kiến trúc](docs/architecture/system-overview.md) · [Vận hành](docs/guides/configuration.md) · [Ma trận truy vết](docs/verification/requirements-traceability.csv) |
| [reports/](reports/README.md) | [So sánh](reports/engine-comparison.md) · [Bằng chứng](reports/evidence/README.md) · [Nghiệm thu](reports/acceptance-checklist.md) |

Xem [quy ước lưu trữ](docs/architecture/repository-layout.md). Các lệnh dưới đây dùng [Compose gốc](docker-compose.yml) cho lab phân quyền. [Moodle tích hợp](docs/guides/moodle-sso.md) có cấu hình cổng và cơ sở dữ liệu riêng.

## Services, Loopback Port Map & Pinned Tool Versions (`NFR-03` / HD Section 4)

The authorization services default to loopback bindings. The separate Moodle gateway publishes port `8080` on IPv4 interfaces for LAN access. PostgreSQL services are on internal Docker networks.

| Component          | Stack Directory                 | Default Address                                      | Pinned Image / Runtime                                            | Interface              | Guide                                                 |
| :----------------- | :------------------------------ | :--------------------------------------------------- | :---------------------------------------------------------------- | :--------------------- | :---------------------------------------------------- |
| **Decision API**   | `infrastructure/decision-api/`  | `http://127.0.0.1:8000`                              | `python:3.12-slim` (FastAPI `0.115.12`)                           | `IF-01`, `IF-05`       | [API Guide](infrastructure/decision-api/README.md)    |
| **Moodle LMS Lab** | `infrastructure/moodle/`        | `http://localhost:8080` locally, `MOODLE_URL` on LAN | Moodle `v4.5.8`, Nginx `1.28-alpine`, PG16                        | LMS Web UI             | [Moodle Guide](infrastructure/moodle/README.md)       |
| **Keycloak**       | `infrastructure/keycloak/`      | `http://127.0.0.1:8081`                              | `quay.io/keycloak/keycloak:26.4.7` + PG16                         | `IF-02` (UMA Decision) | [Keycloak Guide](infrastructure/keycloak/README.md)   |
| **OPA**            | `infrastructure/opa/`           | `http://127.0.0.1:8181`                              | `openpolicyagent/opa:1.9.0-static`                                | `IF-03` (Rego REST)    | [OPA Guide](infrastructure/opa/README.md)             |
| **Cedar (Rust)**   | `infrastructure/cedar-service/` | `http://127.0.0.1:8182`                              | `rust:1.89-bookworm` → `debian:bookworm-slim` (`cedar-policy` v4) | `IF-04` (Cedar HTTP)   | [Cedar Guide](infrastructure/cedar-service/README.md) |

**Offline Image Pre-Pull List (HD Section 4):** `quay.io/keycloak/keycloak:26.4.7`, `postgres:16-bookworm`, `openpolicyagent/opa:1.9.0-static`, `rust:1.89-bookworm`, `debian:bookworm-slim`, `python:3.12-slim`, `moodlehq/moodle-php-apache:8.3`, `nginx:1.28-alpine`.

---

## Quick Start

### 1. Validate All Stacks & Host-Side Tests (No Docker Daemon Required)

```bash
# Validate the root, five services and the Moodle SSO profile
bash scripts/check-compose.sh

# Host-side test entry point
bash scripts/evaluate.sh --host-only
cargo test --locked --manifest-path src/cedar-service/Cargo.toml
```

### 2. Configure, Start & Verify the Authorization Platform

```bash
# 1. Prepare credentials and render the realm import file
python3 infrastructure/keycloak/scripts/render_realm.py prepare

# 2. Build and start Keycloak, OPA, Cedar, and Decision API
docker compose up -d --build --wait

# 3. Verify 15/15 shared cases directly against the 3 engines
python3 scripts/verification/verify_engines.py keycloak opa cedar --wait

# 4. Run full conformance + FR-07 audit + NFR-04 verification via Decision API and export evidence
python3 scripts/verification/verify_conformance.py --wait --export-evidence

# 5. Run fair p50/p95/p99 latency benchmark (100 warm-up rounds + 1,000 measurement rounds x 15 cases)
python3 scripts/verification/benchmark_engines.py --warmup-rounds 100 --rounds 1000 --export-evidence
```

Each standalone export creates a separate directory in `reports/runs/`. Use `bash scripts/evaluate.sh --host-only --export-evidence` for a local sample report. Full evaluation manages service startup and shutdown as described in the [script guide](scripts/README.md).

For a clean realm rebuild or a policy update, follow the [Keycloak lifecycle guide](infrastructure/keycloak/README.md#apply-changes-to-a-realm).

### 3. Start Moodle LMS Lab (Independent Stack)

```bash
bash infrastructure/moodle/manage.sh configure
bash infrastructure/moodle/manage.sh demo
```

---

## Documentation index

[Documentation](docs/README.md) · [Original assignment catalog](docs/specifications/originals/README.md) · [Service source](src/README.md) · [Host tests](tests/README.md) · [Verification guide](docs/verification/testing-guide.md) · [Reports](reports/README.md)
