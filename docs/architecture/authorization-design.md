# Authorization, Interface, and Data Design

> **Project:** Fine-Grained Authorization for LMS and Curriculum Management: Keycloak, OPA, and Cedar  
> **Reference Specifications:** [SRS_N06_K6_Phan_quyen.docx](../specifications/originals/README.md) (`SRS-TTTN-K6` v0.9) · [HD_N06_K6_Phan_quyen.docx](../specifications/originals/README.md) (`HD-TTTN-K6`)  
> **Team:** Group 6 — Phan Ngoc My & Ngo Duc Vuong

---

## 1. Purpose & Locked Architecture Decisions

This document defines the shared technical contract between team members per **HD Sections 3 & 5**: service topology, external interface contracts (`IF-01`..`IF-05`), logical data models (`DR-01`..`DR-04`), policy mapping across all three authorization engines (**Keycloak Authorization Services**, **OPA**, and **Cedar**), fair `p95` benchmarking methodology (`FR-08`), and security controls (`NFR-01`..`NFR-04`).

### Core Architectural Decisions

1. **Three independent HTTP policy engines on the internal `authz_net` Docker network:**
   - **Keycloak `26.4.7`** + PostgreSQL 16 (`http://keycloak:8080`, host `127.0.0.1:8081`) — `IF-02`
   - **OPA `1.9.0-static`** (`http://opa:8181`, host `127.0.0.1:8181`) — `IF-03`
   - **Cedar Rust HTTP service** (`axum` 0.8 + `cedar-policy` v4, `http://cedar:8182`, host `127.0.0.1:8182`) — `IF-04`
   - **Decision API (FastAPI)** (`http://decision-api:8000`, host `127.0.0.1:8000`) — `IF-01` & `IF-05`
   - _Rationale:_ Prevents the unfair comparison pitfall (HD Section 12) of benchmarking an in-process library against remote HTTP services, while reporting **End-to-End API latency (`latency_ms`)** separately from **Engine latency (`engine_latency_ms`)**.
2. **Pure JSON Native Roles + Resources + Scopes + Scope-Based Permissions in Keycloak** ([policies/keycloak/](../../policies/keycloak/)):
   - Avoids legacy JavaScript policies (Keycloak 26 requires packaging and deploying custom JARs).
   - Generates a 100% reproducible realm import artifact via [render_realm.py](../../infrastructure/keycloak/scripts/render_realm.py).
3. **Boundary Case Rules (`CT02`, `CT06`, `LM03`, `LM09`):**
   - `CT02`: Primary-faculty lecturers are granted both `view` and `edit` on own-faculty syllabi (extends `FR-01`).
   - `CT06`: Retains `expected: deny` from `data/sample/cases.yaml` — dual-faculty lecturer `gv_kiem_2khoa` (`khoa = CNTT`, `khoa_phu = ["TOAN"]`) may only access primary-faculty (`CNTT`) syllabi, not secondary faculties (`khoa_phu`).
   - `LM03`: Withdrawn student (`sv_huy` in `unenrolled`) is denied course access.
   - `LM09`: Unknown subject (`khach_la`) is denied under **default-deny**.
4. **Evidence Directory Convention:**
   - All acceptance evidence is stored uniformly under `reports/evidence/` (`FR-01`..`FR-08`, `NFR-01`..`NFR-04`) with the sign-off table in `reports/acceptance-checklist.md`, mapped explicitly in [docs/verification/requirements-traceability.csv](../verification/requirements-traceability.csv).

---

## 2. External Interface Contracts (`IF-01` .. `IF-05`)

### 2.1 `IF-01` — Decision API (`POST /v1/authorize`)

**Identity Resolution (Dual Auth Mode):**

- **`bearer_jwt` (Zero-Trust Mode):** When a request includes `Authorization: Bearer <JWT>`, the Decision API verifies the token via Keycloak OIDC `/protocol/openid-connect/userinfo`, extracts `preferred_username` as the authoritative `subject` (ignoring body `subject`), and forwards the token directly to Keycloak UMA when `engine="keycloak"`. Invalid or expired tokens return **HTTP 401**.
- **`lab_subject` (Lab Conformance & Benchmark Mode):** When `LAB_SUBJECT_MODE=true` and no Bearer token is provided, the API reads `subject` from the JSON body to evaluate all 15 cases in `data/sample/cases.yaml` (including `LM09` - `khach_la`) and records `auth_mode: "lab_subject"` in the audit log.

**Request Body:**

```json
{
  "subject": "gv_cntt_01",
  "action": "edit",
  "resource": { "type": "syllabus", "id": "DC-CNTT-001" },
  "engine": "opa"
}
```

**Response Body (HTTP `200 OK` for both `allow` and `deny`):**

```json
{
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "decision": "allow",
  "allow": true,
  "reason_code": "ALLOW_POLICY_GRANTED",
  "reason": "Access granted by authorization policy.",
  "engine": "opa",
  "subject": "gv_cntt_01",
  "action": "edit",
  "resource": { "type": "syllabus", "id": "DC-CNTT-001" },
  "auth_mode": "lab_subject",
  "timestamp": "2026-12-11T02:00:00.123456Z",
  "latency_ms": 2.145,
  "engine_latency_ms": 0.912,
  "determining_policies": []
}
```

**Error Isolation (Operational Errors vs. Policy `deny`):**

- **HTTP `422 Unprocessable Entity`:** Invalid request shape (`action` outside `{view, edit}`, `resource.type` outside `{syllabus, course}`, blank `subject` or `resource.id`).
- **HTTP `401 Unauthorized`:** Invalid/expired Bearer JWT, or missing token when `LAB_SUBJECT_MODE=false`.
- **HTTP `503 Service Unavailable` (`ENGINE_UNAVAILABLE`):** Engine timeout, transport error, or HTTP 5xx. The API records an audit entry with `decision: "error"`, `status: "engine_error"` and **never** coerces operational failures into policy `deny`.

**Cross-Engine Comparison Endpoint (`POST /v1/authorize/compare`):**

- Evaluates all three engines (`keycloak`, `opa`, `cedar`) sequentially for the same `{subject, action, resource}`, appends 3 independent audit log records (`DR-04`), and returns `consistent: bool` with per-engine details.

### 2.2 Mapping to the Three Policy Engines (`IF-02`, `IF-03`, `IF-04`)

| Dimension | `IF-02` Keycloak (`26.4.7`) | `IF-03` OPA (`1.9.0-static`) | `IF-04` Cedar (`cedar-policy` v4) |
| :--- | :--- | :--- | :--- |
| **Internal Endpoint** | `POST http://keycloak:8080/realms/k6-lab/protocol/openid-connect/token` | `POST http://opa:8181/v1/data/k6/authz/decision` | `POST http://cedar:8182/v1/authorize` |
| **Subject** | User token issued by `k6-lab-runner` (or forwarded Bearer JWT) | `input.subject` → lookup in `data.users[input.subject]` | `User::"<subject>"` |
| **Action** | UMA scope (`view` / `edit`) | `input.action` (`view` / `edit`) | `Action::"view"` / `Action::"edit"` |
| **Resource** | `permission=<type>:<id>#<action>`, `audience=k6-decision-api`, `response_mode=decision` | `input.resource = {type, id}` → `data.syllabi` / `data.courses` | `Syllabus::"<id>"` / `Course::"<id>"` |
| **API Hardening** | Database isolated on `keycloak_backend` (`internal: true`) | `--authorization=basic` + `policies/opa/server.rego` | `ValidationMode::Strict` + `read_only: true` + `cap_drop: [ALL]` |

### 2.3 `IF-05` — Audit Logs & Metrics (`GET /v1/audit/logs`, `GET /v1/metrics`, `GET /health`, `GET /ready`)

- `GET /v1/audit/logs`: Reads the JSONL log (newest first), supporting filters by `engine`, `decision`, `subject`, `request_id`, `status`, and pagination (`limit` `1..1000`, `offset`).
- `GET /v1/metrics`: Aggregates per-engine `total`, `allow`, `deny`, `errors`, `min_ms`, `mean_ms`, `p50_ms`, `p90_ms`, `p95_ms`, `p99_ms`, `max_ms`, plus separate `engine_*_ms` percentiles (excluding `engine_error` samples from valid decision latency percentiles).
- `GET /health` & `GET /ready`: Reports diagnostic status (`ok` / `degraded`) and downstream latency for `keycloak`, `opa`, `cedar`; `/ready` returns HTTP `503` until all three engines are healthy.

---

## 3. Logical Data Model (`DR-01` .. `DR-04`)

- **`DR-01` Sample Users** (`data/sample/data.json#users`): 6 synthetic accounts (`gv_cntt_01`, `gv_toan_01`, `gv_kiem_2khoa`, `sv_01`, `sv_02`, `sv_huy`) with `role`, `khoa`, `khoa_phu`, and `courses_teach`.
- **`DR-02` Sample Syllabi** (`data/sample/data.json#syllabi`): 2 syllabi across two distinct faculties (`DC-CNTT-001` — `CNTT`, `DC-TOAN-001` — `TOAN`).
- **`DR-03` Sample Courses** (`data/sample/data.json#courses`): 2 courses (`LMS-ATTT01`, `LMS-GT01`) isolated from production Moodle, defining `instructors`, `enrolled`, and `unenrolled`.
- **`DR-04` Decision Audit Record** (`decisions.jsonl`, managed by [src/decision-api/app/audit.py](../../src/decision-api/app/audit.py)): 14 canonical fields (`request_id`, `timestamp`, `subject`, `action`, `resource`, `decision`, `allow`, `reason_code`, `reason`, `engine`, `auth_mode`, `status`, `latency_ms`, `engine_latency_ms`).

---

## 4. Fair Latency Benchmarking (`FR-08`) & Security Controls (`NFR-01` .. `NFR-04`)

- **Benchmarking Protocol (`FR-08`)** ([scripts/verification/benchmark_engines.py](../../scripts/verification/benchmark_engines.py)):
  - Warm-up: `100` rounds × 15 cases = `1,500` requests/engine (excluded from metrics).
  - Measurement: `1,000` rounds × 15 cases = `15,000` requests/engine (`45,000` total) over the same `KeepAliveClient` targeting `POST http://127.0.0.1:8000/v1/authorize` with JSONL audit logging enabled.
  - The Keycloak adapter reuses short-lived in-memory OIDC access tokens (refreshed 30s before expiry) so benchmarks measure UMA policy evaluation rather than repeated PBKDF2 password hashing.
  - Exports compressed raw data `reports/runs/<run>/FR-08/raw_latencies.csv.gz`, `summary.json`, and `benchmark_report.md` with host CPU/RAM/OS/Docker specs.
- **`NFR-01` (Operational Isolation):** Authorization services bind to `127.0.0.1`, all secrets are generated locally into `0600` gitignored `.env` files, zero production URLs exist, verified statically in `tests/test_policy_conformance.py`.
- **`NFR-02` (Single Shared Case Table):** Exactly one `cases.yaml` exists across the repository ([data/sample/cases.yaml](../../data/sample/cases.yaml)), enforced by `test_single_shared_cases_yaml_nfr02`.
- **`NFR-03` (Clean Reproducibility):** Full clean-machine rebuild procedure documented in [README.md](../../README.md) using `render_realm.py prepare` and `docker compose up -d --build --wait`.
- **`NFR-04` (Safe Denial Reasons):** Static neutral reason mapping in [src/decision-api/app/reasons.py](../../src/decision-api/app/reasons.py), verified automatically against cross-user/resource leakage via `check_nfr04_leakage`.
