# Master Project Plan: Academic Zero-Trust Authorization Platform (`SRS-TTTN-K6`)

> **Last Updated:** 2026-12-12  
> **Specifications:** [SRS_N06_K6_Phan_quyen.docx](../specifications/originals/README.md) (`SRS-TTTN-K6` v0.9 — 2026-10-25) & [HD_N06_K6_Phan_quyen.docx](../specifications/originals/README.md) (`HD-TTTN-K6` — 2026-11-05)  
> **Progress Roadmap & Checklist:** [docs/planning/roadmap.md](roadmap.md)

## Kế hoạch kiểm chứng triển khai ngày 12/12/2026

**Mục tiêu nghiệm thu** theo SRS §1.2, §2.1–2.3, §3 và §4.1 là đánh giá cùng chính sách đề cương và khóa học trên Keycloak Authorization Services, OPA, Cedar. Đã đối chiếu [hai tệp gốc và mã kiểm tra](../specifications/originals/README.md). HD §2 giới hạn triển khai ở lab. Cách trình bày trang đăng nhập là lựa chọn thiết kế cho bản demo. SRS và HD không chỉ định bố cục hay nhận diện thương hiệu.

| Ưu tiên | Căn cứ | Việc thực hiện và điều kiện hoàn tất | Trạng thái |
| --- | --- | --- | --- |
| 1. Tách môi trường | SRS §1.2, §2.3, NFR-01, HD §2 | Một cổng Moodle, Keycloak nội bộ, realm và dữ liệu mẫu. | Đã kiểm tra với gateway tạm. Cần triển khai lại Compose và kiểm chứng việc gỡ cổng Keycloak cũ. |
| 2. Kiểm tra luồng học tập | SRS §2.2, demo bổ sung | Xác thực cùng địa chỉ Moodle và đối chiếu cả ba engine ngay khi truy cập khóa học. | [16 nhóm và 48 dòng audit](../../reports/reviews/moodle-compare.md). |
| 3. Kiểm tra luật và nhật ký | SRS FR-01–07, NFR-02, NFR-04, HD §6–7 | Đọc [một bảng ca](../../data/sample/cases.yaml), chạy 15 ca qua mỗi engine, đối chiếu 45 quyết định với audit, kiểm tra lý do từ chối. | [Ma trận đã lưu](../../reports/evidence/FR-06/conformance_matrix.md) và [đối chiếu nhật ký](../../reports/evidence/FR-07/audit_verification.md). Cần chạy lại sau khi dựng trên máy sạch. |
| 4. Đo cùng điều kiện | FR-08, HD §7, §12 | Chạy 100 vòng làm nóng rồi 1.000 vòng đo theo quy ước dự án. Mỗi vòng gồm 15 ca cho từng engine, cùng API và thời gian đo phía client. Lưu p95, số lỗi, cấu hình máy và CSV. | [45.000 mẫu trước đây](../../reports/engine-comparison.md). [14 ca SSO có token](../../reports/reviews/moodle-sso-benchmark.md) là phép đo bổ sung. Không trộn hai tập. |
| 5. Dựng lại độc lập | NFR-03, SRS §4.1, HD §9–11 | Trên máy sạch, làm theo README từ đầu, ghi phiên bản, lệnh, kết quả 15 ca và ảnh hoặc video. Rà soát trước khi lưu bằng chứng. | **Chờ thực hiện.** Kiểm tra trên stack đang chạy hoặc khởi động lại volume cũ chưa đáp ứng tiêu chí này. |
| 6. Chốt hồ sơ | SRS §4.1–4.3, HD §6 và §11 | Đối chiếu quy tắc với DB_CTDT lab được phép đọc, xác nhận CT06 với giảng viên, rà soát [ma trận truy vết](../verification/requirements-traceability.csv) và [bảng nghiệm thu](../../reports/acceptance-checklist.md). | Chưa có bằng chứng xác nhận quy tắc từ DB_CTDT hoặc buổi nghiệm thu cuối. |

**Phân công theo SRS §4.2.** Phan Ngọc My phụ trách đề cương, Keycloak và OPA. Ngô Đức Vương phụ trách khóa học, Cedar và đo độ trễ. Hai phần cùng kiểm tra FR-06, FR-07. Mốc tiếp theo là dựng lại từ [README](../../README.md) và lưu bằng chứng NFR-03 theo [kịch bản kiểm thử](../verification/testing-guide.md).

**Cách đọc kết quả.** Hôm nay đã kiểm tra đăng nhập và mở trang bằng tài khoản giả lập. Trình kiểm tra cả 15 ca vẫn chạy riêng qua API để bao phủ cả những ca nằm ngoài các trang Moodle. Màn hình đăng nhập không thay thế các ca đề cương FR-01–02 hoặc báo cáo p95. Các ID KC-5 và KC-6 bên dưới là ký hiệu của nhóm.

### Design decisions

1. **Core Scope:** Complete 100% of mandatory `SRS-TTTN-K6` requirements (`Decision API`, `Audit/Metrics`, `Conformance`, `Benchmark p95`, documentation, and acceptance evidence); the [Moodle SSO lab](../guides/moodle-sso.md) is optional. The control dashboard remains a proposal.
2. **Strict `NFR-02` Hygiene:** Removed all legacy prototype copies (`data/DACN/`, `docs/agy/`); `data/sample/cases.yaml` is the sole `cases.yaml` across the entire repository.
3. **Dual Identity Mode (`IF-01`):** Supports both `Authorization: Bearer <JWT>` (verified against Keycloak → `auth_mode="bearer_jwt"`) and `LAB_SUBJECT_MODE=true` (`auth_mode="lab_subject"`).
4. **Canonical `reason_code` Policy:** Keeps `policies/opa/authz.rego` minimal (`ALLOW_POLICY_GRANTED` / `DENY_POLICY_REJECTED`); the Decision API statically maps every engine's `reason_code` to neutral, non-leaking reason messages (`NFR-04`).
5. **Fair Benchmark Protocol (`FR-08`):** Default `100` warm-up rounds (`1,500` req/engine) + `1,000` measurement rounds × 15 cases = `15,000` req/engine (`45,000` total, configurable via `--warmup-rounds` / `--rounds`), exporting Markdown + `summary.json` + `raw_latencies.csv.gz` with audit logging enabled; conformance runs first to capture a clean 45-line audit snapshot for `FR-07`.
6. **Hardened Decision API Stack:** Dedicated `infrastructure/decision-api/` stack (`docker-compose.yml`, `.env.example`, `README.md`, `127.0.0.1:8000`, `authz_net`, `read_only`, `cap_drop: [ALL]`, `healthcheck`, `api_logs:/app/logs`), included in root `docker-compose.yml` and sharing `infrastructure/keycloak/.env` without duplicating credentials.
7. **Evidence Directory Convention:** Stores all acceptance evidence under `reports/evidence/` (`FR-01`..`FR-08`, `NFR-01`..`NFR-04`) and sign-off table in `reports/acceptance-checklist.md`, mapped explicitly in `docs/architecture/authorization-design.md` and `docs/verification/requirements-traceability.csv`.

---

## 1. SRS & Implementation Guide Analysis (`SRS-TTTN-K6` / `HD-TTTN-K6`)

### 1.1 Project Metadata & Governance

| Item | Specification Requirement |
| :--- | :--- |
| **Title** | Fine-Grained Authorization for LMS and Curriculum Management: Keycloak, OPA, and Cedar |
| **Standards** | `SRS-TTTN-K6` v0.9 (2026-10-25) · `HD-TTTN-K6` (2026-11-05) · `ISO/IEC/IEEE 29148:2018`, `IEEE Std 830-1998`, Personal Data Protection Law (2025) |
| **Team** | **Group 6** — **Phan Ngoc My** & **Ngo Duc Vuong** |
| **Target Domains** | LMS (Moodle) and Curriculum Management (`curriculum.syllabus` model) running exclusively on an isolated **lab realm** (`k6-lab`) |
| **Duration** | 8–12 weeks (HD Section 10 provides a 12-week roadmap and 8-week compressed schedule; definition lock and clean-machine rebuild milestones are mandatory) |
| **Completion Criterion (SRS 1.1)** | A requirement is complete only when verified with evidence matching its SRS Verification column (`Test` / `Review` / `Demo`) |
| **Scope Changes (SRS 4.3)** | Any requirement change must be logged in the revision history and approved by the instructor before taking effect |
| **Version Verification (HD Section 4)** | Pin exact stable tool versions in `README.md` (including offline Docker image list) and record access dates for online references |

### 1.2 In-Scope Deliverables vs. Mandatory Exclusions (SRS 1.2, 2.3, 2.4 & HD Section 2)

**In Scope (Mandatory):**
1. Faculty-scoped syllabus `edit` (and supplementary `view`) permissions restricted to the lecturer's **primary faculty** (`FR-01`, `FR-02`).
2. Course-scoped LMS `view` permission for **enrolled students** (`FR-03`, `FR-04`) and `view`/`edit` permissions for **assigned instructors** (`FR-05`).
3. Three independent policy engines (**Keycloak Authorization Services**, **OPA/Rego**, **Cedar**) evaluating the **same shared case table** (`cases.yaml`) with identical decisions (`FR-06`), per-request audit logging (`FR-07`), and fair `p95` latency benchmarks (`FR-08`).

**Strictly Out of Scope (`NFR-01`):**
- Never modify authorization on the production Curriculum Management system.
- Never modify or point configuration at the university's production Keycloak cluster; never commit real credentials.
- Never install new authorization modules onto the production Moodle LMS.
- Never copy or process real user personal data.

### 1.3 Complete 21-Requirement Matrix (`IF`, `DR`, `FR`, `NFR`)

#### A. External Interfaces (`IF-01` .. `IF-05` — SRS 3.1)

| ID | Interface | Specification | Implementation Component |
| :--- | :--- | :--- | :--- |
| `IF-01` | **Decision API** | Accepts `{subject, action, resource, engine}`, returns `allow`/`deny` + safe reason, records `DR-04`. | `src/decision-api/app/main.py` (`POST /v1/authorize`, `/v1/authorize/compare`) |
| `IF-02` | **Keycloak Authorization Services** | Resource server `k6-decision-api` (`ENFORCING`), UMA ticket `response_mode=decision`. | `infrastructure/keycloak/`, `policies/keycloak/`, `src/decision-api/app/engines/keycloak.py` |
| `IF-03` | **OPA** | `opa run --server`, Rego v1 + `data.json`, `POST /v1/data/k6/authz/decision`. | `infrastructure/opa/`, `policies/opa/`, `src/decision-api/app/engines/opa.py` |
| `IF-04` | **Cedar** | `cedar-policy` Rust + `schema.cedarschema` + `policies.cedar` + Entities from `data.json`. | `infrastructure/cedar-service/`, `src/cedar-service/`, `policies/cedar/`, `src/decision-api/app/engines/cedar.py` |
| `IF-05` | **Audit Logs & Metrics** | Inspect recorded decisions and per-engine `p95` latency. | `src/decision-api/app/main.py` (`GET /v1/audit/logs`, `GET /v1/metrics`) |

#### B. Logical Data Entities (`DR-01` .. `DR-04` — SRS 3.3)

| ID | Entity | Minimum Attributes | Source |
| :--- | :--- | :--- | :--- |
| `DR-01` | Sample Users | ID, role, faculty or course list (synthetic only) | `data/sample/data.json` (6 users) |
| `DR-02` | Sample Syllabi | ID, faculty (at least 2 faculties) | `data/sample/data.json` (`DC-CNTT-001`, `DC-TOAN-001`) |
| `DR-03` | Sample Courses | ID, instructors, enrolment lists (isolated from production LMS) | `data/sample/data.json` (`LMS-ATTT01`, `LMS-GT01`) |
| `DR-04` | Decision Record | Subject, action, resource, decision, reason, engine, timestamp, latency | `src/decision-api/app/audit.py` (`decisions.jsonl`) |

#### C. Functional Requirements (`FR-01` .. `FR-08` — SRS 3.2 & HD Section 7)

| ID | Name | Owner (SRS 4.2) | Cases | Evidence Directory |
| :--- | :--- | :--- | :--- | :--- |
| `FR-01` | Edit Own-Faculty Syllabus | Phan Ngoc My | `CT01` (`edit`), `CT02` (`view`) | `reports/evidence/FR-01/` |
| `FR-02` | Block Other-Faculty Syllabus | Phan Ngoc My | `CT03`..`CT06` (incl. dual-faculty boundary `CT06`) | `reports/evidence/FR-02/` |
| `FR-03` | Enrolled Student Views Course | Ngo Duc Vuong | `LM01` | `reports/evidence/FR-03/` |
| `FR-04` | Block Unenrolled / Withdrawn / Student Edit | Ngo Duc Vuong | `LM02`..`LM04`, `LM09` | `reports/evidence/FR-04/` |
| `FR-05` | Assigned Course Instructor | Ngo Duc Vuong | `LM05`..`LM08` | `reports/evidence/FR-05/` |
| `FR-06` | Identical 3-Engine Results | My & Vuong | All 15 cases in `data/sample/cases.yaml` | `reports/evidence/FR-06/` |
| `FR-07` | Per-Call Audit Logging | My & Vuong | Every `IF-01` request | `reports/evidence/FR-07/` |
| `FR-08` | Fair `p95` Latency Benchmark | Ngo Duc Vuong | 100 warm-up + 1,000 rounds × 15 cases | `reports/evidence/FR-08/` |

#### D. Non-Functional Requirements (`NFR-01` .. `NFR-04` — SRS 3.4 & HD Section 9)

| ID | Category | Verification | Evidence Directory |
| :--- | :--- | :--- | :--- |
| `NFR-01` | Production Isolation | Review | `reports/evidence/NFR-01/` |
| `NFR-02` | Single Shared Case Table | Review | `reports/evidence/NFR-02/` |
| `NFR-03` | Clean-Machine Rebuild | Demo | `reports/evidence/NFR-03/` |
| `NFR-04` | Non-Leaking Denial Reasons | Test | `reports/evidence/NFR-04/` |

---

## 2. Guarding Against the 4 Common Pitfalls (HD Section 12)

1. **Unfair latency comparison (in-process vs. HTTP):** Solved by running all three engines (`keycloak:8080`, `opa:8181`, `cedar:8182`) as independent HTTP services on `authz_net` behind the same Decision API (`decision-api:8000`), reporting both `latency_ms` and `engine_latency_ms`.
2. **Separate per-member test tables:** Enforced by `test_single_shared_cases_yaml_nfr02` ensuring `data/sample/cases.yaml` is the only case table in the repository.
3. **Leaking enrolment rosters or user attributes in deny reasons (`NFR-04`):** Enforced via static neutral messages in `src/decision-api/app/reasons.py` and automated `check_nfr04_leakage` assertions.
4. **Legacy Keycloak JavaScript policies:** Avoided completely by using Pure JSON Native Roles + Resources + Scopes + Scope-Based Permissions ([policies/keycloak/](../../policies/keycloak/)), documenting the $O(N+M)$ scaling trade-off in [reports/engine-comparison.md](../../reports/engine-comparison.md).

---

## 3. Target Architecture & Port Allocation

```mermaid
flowchart LR
    Runner["Conformance & Benchmark Runners\n(scripts/verification/ reading data/sample/cases.yaml)"] -->|"IF-01: POST /v1/authorize\n127.0.0.1:8000"| API["Decision API (FastAPI)\nsrc/decision-api/ (:8000)"]
    Evaluator["Evaluator / Swagger UI"] -->|"IF-05: GET /v1/audit/logs, /v1/metrics"| API

    subgraph AuthzNet["Docker Network: authz_net (academic-zero-trust-authz)"]
        API -->|"IF-02: OIDC + UMA Ticket\nhttp://keycloak:8080"| KC["Keycloak 26.4.7\n127.0.0.1:8081"]
        API -->|"IF-03: POST /v1/data/k6/authz/decision\nhttp://opa:8181"| OPA["OPA 1.9.0-static\n127.0.0.1:8181"]
        API -->|"IF-04: POST /v1/authorize\nhttp://cedar:8182"| Cedar["Cedar Service (Rust)\n127.0.0.1:8182"]
    end

    KC ---|"keycloak_backend (internal)"| PG["PostgreSQL 16"]
    API -->|"DR-04 / FR-07: Append JSONL"| Audit["Audit Log\n(decisions.jsonl)"]

    subgraph MoodleLab["Independent Stack: k6-moodle-lab"]
        Moodle["Moodle 4.5.8 + Nginx\nGateway :8080"]
    end
```

| Service | Stack / Source Directory | Host Endpoint | Internal Address (`authz_net`) | Interface |
| :--- | :--- | :--- | :--- | :--- |
| **Decision API (FastAPI)** | `infrastructure/decision-api/`, `src/decision-api/` | `http://127.0.0.1:8000` | `http://decision-api:8000` | `IF-01`, `IF-05` |
| **Moodle LMS Lab** | `infrastructure/moodle/` | `MOODLE_URL` via gateway `:8080` | _(independent stack `k6-moodle-lab`)_ | LMS Web UI |
| **Keycloak 26.4.7** | `infrastructure/keycloak/` | `http://127.0.0.1:8081` | `http://keycloak:8080` | `IF-02` (UMA) |
| **OPA 1.9.0-static** | `infrastructure/opa/` | `http://127.0.0.1:8181` | `http://opa:8181` | `IF-03` (Rego) |
| **Cedar (Rust / Axum)** | `infrastructure/cedar-service/`, `src/cedar-service/` | `http://127.0.0.1:8182` | `http://cedar:8182` | `IF-04` (Cedar v4) |

---

## 4. Five-Phase Execution Strategy

1. **Phase 1 — Decision API, 3 HTTP Engine Adapters & Audit/Metrics (`src/decision-api/`):** Complete `config.py`, `models.py`, `reasons.py`, `audit.py`, `engines/{base,opa,cedar,keycloak}.py`, `main.py` (`IF-01`, `IF-05`, dual auth `bearer_jwt`/`lab_subject`, HTTP `503` operational error isolation), and `pyproject.toml`.
2. **Phase 2 — Hardened Docker Infrastructure (`infrastructure/`, `docker-compose.yml`):** Standardize all 5 stacks on `docker-compose.yml` (+ `docker-compose.db.yml`), add `infrastructure/decision-api/`, unify authz stacks in root `docker-compose.yml`, and enforce cross-stack tests in `tests/test_infrastructure.py`.
3. **Phase 3 — Automated Verification & Benchmark Suites (`tests/`, `scripts/verification/`):** Stdlib-only host tests (`test_decision_api.py`, `test_policy_conformance.py`), live conformance & evidence exporter (`verify_conformance.py`), and fair `p50/p95/p99` benchmark runner (`benchmark_engines.py`).
4. **Phase 4 — Live Execution, Evidence Export & Clean Rebuild (`reports/evidence/`):** Run conformance (`15/15` × 3 engines, `45/45` audit records, `0` `NFR-04` violations), run 45,000-request benchmark (`FR-08`), verify `NFR-01`/`NFR-02`, and record clean rebuild rehearsal (`NFR-03`).
5. **Phase 5 — Formal Documentation & Acceptance Sign-Off (`docs/`, `reports/`, `README.md`):** Complete `authorization-design.md`, `requirements-traceability.csv`, `engine-comparison.md`, `acceptance-checklist.md`, and synchronize all repository READMEs.

---

## 5. Team Ownership & Post-SRS Extensions

### 5.1 Division of Responsibilities (SRS 4.2 & HD Section 3)

| Member | Primary SRS Ownership | Core Deliverables |
| :--- | :--- | :--- |
| **Phan Ngoc My** | `FR-01`, `FR-02`, Keycloak & OPA portions of `FR-06`, `FR-07` | Keycloak declarative JSON realm & OPA Rego v1 policies, `keycloak.py` & `opa.py` adapters, `NFR-01`/`NFR-02` review, independent clean-machine rebuild (`NFR-03`), Keycloak & OPA analysis in design/comparison docs. |
| **Ngo Duc Vuong** | `FR-03`, `FR-04`, `FR-05`, `FR-08`, Cedar portion of `FR-06`, `FR-07` | Cedar Rust HTTP microservice (`src/cedar-service/`), FastAPI Decision API core & `audit.py`/`metrics`, `infrastructure/decision-api/`, `verify_conformance.py` & `benchmark_engines.py`, evidence aggregation & `requirements-traceability.csv`. |

### 5.2 Optional lab extensions and research proposals

1. **KC-5** uses the public OIDC client `k6-moodle` with PKCE and six pre-provisioned lab users. See [the sign-in flow](../guides/moodle-sso.md).
2. **KC-6** uses [auth_k6](../../src/moodle/auth/k6/) to check course access through the Decision API. Event observers and single logout are still proposals.
3. **Persistent PostgreSQL Storage & Control Dashboard:** Add `authz-db` (`authz_decisions`, `moodle_events`, `session_audit_actions`) and a live web Control Dashboard (`/dashboard`) for session management, live event monitoring, and 3-engine policy testing.
4. **Research Extensions (HD Section 13):** Formal policy verification using Cedar analysis tools vs. test-based verification; unified authorization architecture for LMS + Curriculum Management + VLE backed by Keycloak IdP.
