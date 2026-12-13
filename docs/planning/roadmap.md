# Implementation Roadmap & Progress Checklist (`SRS-TTTN-K6`)

> **Last Updated:** 2026-12-12  
> **Master Plan:** [docs/planning/project-plan.md](project-plan.md)  
> **Original Specifications:** [SRS_N06_K6_Phan_quyen.docx](../specifications/originals/README.md) (`SRS-TTTN-K6` v0.9) · [HD_N06_K6_Phan_quyen.docx](../specifications/originals/README.md) (`HD-TTTN-K6`)

---

## 1. Workstream Progress Overview

| Workstream                                                    | SRS / HD Mapping                                     | Current Status                                                                                                                             | Completion |
| :------------------------------------------------------------ | :--------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------- | :--------- |
| **Part 0 — Domain rules and fixtures** | HD §6, SRS §4.3 | Shared fixtures checked. CT06 and lab database provenance still need confirmation. | Pending review |
| **Part 1 — Three Independent Policy Engines & Docker Stacks** | `IF-02`, `IF-03`, `IF-04`, `NFR-01`                  | Complete (Keycloak `26.4.7`, OPA `1.9.0-static`, Cedar Rust HTTP, Moodle `4.5.8`)                                                          | **100%**   |
| **Part 2 — Unified Decision API, JSONL Audit & Metrics**      | `IF-01`, `IF-05`, `FR-07`, `DR-04`, `NFR-04`         | Complete (`src/decision-api/`, `infrastructure/decision-api/`, integrated into root `docker-compose.yml`)                                  | **100%**   |
| **Part 3 — Automated Test Suites, Conformance & Benchmark**   | `FR-01..06`, `FR-08`, `NFR-02`, `NFR-04`             | Complete (`test_decision_api.py`, `test_policy_conformance.py`, `test_infrastructure.py`, `verify_conformance.py`, `benchmark_engines.py`) | **100%**   |
| **Part 4 — Live Experiments, Evidence & Clean Rebuild**       | `NFR-03`, `reports/evidence/FR-01..08`, `NFR-01..04` | `FR-01..FR-08`, `NFR-01`, `NFR-02`, `NFR-04` exported; pending `NFR-03/rebuild_log.md` rehearsal                                           | ~90%       |
| **Part 5 — Documentation and acceptance** | SRS §4.1, HD §11 | [Comparison](../../reports/engine-comparison.md) available. Independent rebuild and sign-off pending. | In progress |
| **Part 6 — Optional SSO lab** | Internal KC-5 and KC-6 | [Login and course checks](../guides/moodle-sso.md) implemented. Dashboard and broader event coverage remain proposals. | Partial |

---

## 2. 12-Week Schedule (HD Section 10) & Actual Progress

| 12-Week Window  | 8-Week Compressed | Primary Deliverables (HD Section 10)                                                            | Owners                                 | Status                                  |
| :-------------- | :---------------- | :---------------------------------------------------------------------------------------------- | :------------------------------------- | :-------------------------------------- |
| **Weeks 1–2** | Week 1 | Prepare fixtures and confirm the domain rules against the lab | Both | Fixture checks passed. DB_CTDT and CT06 confirmation pending. |
| **Weeks 3–4**   | Weeks 2–3         | My: syllabus rules in OPA; Vuong: course rules in Cedar                                         | My & Vuong                             | **Complete**                            |
| **Weeks 5–6**   | Week 4            | My: Keycloak Authorization Services; Vuong: syllabus rules in Cedar                             | My & Vuong                             | **Complete**                            |
| **Weeks 7–8**   | Weeks 5–6         | Decision API (`IF-01`), audit logging (`FR-07`), metrics (`IF-05`), cross-engine `FR-06` runner | Both                                   | **Complete**                            |
| **Weeks 9–10**  | Week 7            | Latency benchmark (`FR-08`), clean-machine rebuild (`NFR-03`)                                   | Vuong (lead); My (independent rebuild) | **Benchmark done; rebuild log pending** |
| **Weeks 11–12** | Week 8            | Qualitative & quantitative comparison report, traceability matrix, acceptance sign-off          | Both                                   | **In progress**                         |

---

## 3. Detailed Workstream Checklists

### Part 0 — Domain Rules, Shared Fixtures & Scope Governance (HD Sections 2, 6)

- [x] Standardize shared domain data and decision table in [data/sample/](../../data/sample/README.md) (`DR-01`..`DR-03`) with reference assets in `data/examples/`.
- [x] Formalize 4 default-deny rules in [docs/specifications/authorization-rules.md](../specifications/authorization-rules.md) (including `CT02` own-faculty syllabus `view` and `CT06 = deny` primary-faculty boundary).
- [x] Lock all 15 shared cases (`5 allow`, `10 deny`: `CT01..CT06`, `LM01..LM09`) in [data/sample/cases.yaml](../../data/sample/cases.yaml).
- [x] Add domain data integrity assertions (`test_sample_data_integrity`) in [tests/test_policy_conformance.py](../../tests/test_policy_conformance.py).
- [x] Remove legacy reference copies (`data/DACN/`, `docs/agy/`) so exactly one `cases.yaml` exists (`NFR-02`).
- [x] Document shared interface contracts and boundary decisions in [docs/architecture/authorization-design.md](../architecture/authorization-design.md) (HD Section 3 & SRS 4.3).

---

### Part 1 — Three Independent Policy Engines & Docker Lab (`IF-02`, `IF-03`, `IF-04`, `NFR-01`)

#### 1.1 Keycloak Authorization Services (`IF-02` — My)

- [x] Build `infrastructure/keycloak/` with Keycloak `26.4.7` + PostgreSQL `16-bookworm` on `keycloak_backend` (`internal: true`) and `authz_net`, bound to `127.0.0.1:8081`.
- [x] Author pure declarative JSON policies (no JavaScript policies): [infrastructure/keycloak/config/realm-template.json](../../infrastructure/keycloak/config/realm-template.json) and [authorization-settings.json](../../policies/keycloak/authorization-settings.json) (`k6-lab-runner` + `k6-decision-api` `ENFORCING`, 4 resources, 2 scopes, 14 policies/permissions).
- [x] Implement [infrastructure/keycloak/scripts/render_realm.py](../../infrastructure/keycloak/scripts/render_realm.py) generating `0600` `.env` and rendering `.runtime/import/k6-lab-realm.json`.
- [x] Verify 15/15 host-side simulation (`tests/test_policy_conformance.py`) and live UMA (`scripts/verification/verify_engines.py keycloak`).

#### 1.2 Open Policy Agent — OPA (`IF-03` — My)

- [x] Build `infrastructure/opa/` with `openpolicyagent/opa:1.9.0-static`, bound to `127.0.0.1:8181`, `read_only: true`, `cap_drop: [ALL]`, on `authz_net`.
- [x] Author Rego v1 policy [policies/opa/authz.rego](../../policies/opa/authz.rego) and API lockdown [policies/opa/server.rego](../../policies/opa/server.rego).
- [x] Add Rego unit tests [policies/opa/authz_test.rego](../../policies/opa/authz_test.rego) covering all 15 cases + unknown resource + `system.authz` lockdown.
- [x] Keep `authz.rego` minimal (`ALLOW_POLICY_GRANTED` / `DENY_POLICY_REJECTED`) with static safe reason mapping in Decision API.

#### 1.3 Cedar Rust HTTP Service (`IF-04` — Vuong)

- [x] Define [policies/cedar/schema.cedarschema](../../policies/cedar/schema.cedarschema) and 5 `@id`-annotated policies in [policies/cedar/policies.cedar](../../policies/cedar/policies.cedar).
- [x] Implement standalone Rust HTTP service (`axum` 0.8 + `cedar-policy` v4) in [src/cedar-service/](../../src/cedar-service/src/main.rs) with `ValidationMode::Strict` startup checks, `engine_latency_ms`, and `NFR-04`-safe reason codes.
- [x] Build `infrastructure/cedar-service/` bound to `127.0.0.1:8182`, `read_only: true`, `cap_drop: [ALL]`, on `authz_net`.
- [x] Complete Rust unit and HTTP endpoint tests (`cargo test --locked --manifest-path src/cedar-service/Cargo.toml`).

#### 1.4 Moodle LMS Lab & Root Compose

- [x] Build independent `infrastructure/moodle/` stack (Moodle `4.5.8` + Nginx `:8080` + PostgreSQL 16 + Cron + bilingual seed for 6 users and 2 courses).
- [x] Unify all authorization stacks in root [docker-compose.yml](../../docker-compose.yml) via `include:` on `authz_net`.
- [x] Complete cross-stack host infrastructure tests in [tests/test_infrastructure.py](../../tests/test_infrastructure.py).

---

### Part 2 — Unified Decision API, Audit Logging & Metrics (`IF-01`, `IF-05`, `FR-07`, `DR-04`, `NFR-04`)

#### 2.1 FastAPI Application (`src/decision-api/`)

- [x] Implement [config.py](../../src/decision-api/app/config.py) separating `keycloak_token_client_id` (`k6-lab-runner`) from `keycloak_client_id` (`k6-decision-api`).
- [x] Package `src/decision-api/pyproject.toml` and `infrastructure/decision-api/docker/app.Dockerfile` (non-root, `read_only: true` compatible).
- [x] Define Pydantic schemas in `models.py` and static `NFR-04`-safe reason mapping in `reasons.py`.
- [x] Implement shared keep-alive HTTP adapters in `src/decision-api/app/engines/` (`base.py`, `opa.py`, `cedar.py`, `keycloak.py` with per-user token cache and `EngineUnavailableError` isolation).
- [x] Implement concurrency-safe JSONL audit logger and percentile metrics aggregator in `audit.py`.
- [x] Implement `main.py` exposing `GET /health`, `GET /ready`, `POST /v1/authorize` (`IF-01`, dual `bearer_jwt`/`lab_subject` auth, HTTP `200`/`401`/`422`/`503`), `POST /v1/authorize/compare`, `GET /v1/audit/logs` (`IF-05`), and `GET /v1/metrics` (`IF-05`).

#### 2.2 Decision API Docker Stack (`infrastructure/decision-api/`)

- [x] Create `infrastructure/decision-api/docker-compose.yml`, `.env.example`, and `README.md` (`127.0.0.1:8000`, `authz_net`, `no-new-privileges:true`, `cap_drop: [ALL]`, `read_only: true`, `api_logs:/app/logs`, `/ready` healthcheck).
- [x] Include `infrastructure/decision-api/docker-compose.yml` in root [docker-compose.yml](../../docker-compose.yml) and verify all 5 stacks in [tests/test_infrastructure.py](../../tests/test_infrastructure.py).

---

### Part 3 — Automated Testing, Conformance & Benchmarking (`FR-01`..`FR-08`, `NFR-01`, `NFR-02`, `NFR-04`)

- [x] Direct 3-engine conformance runner [scripts/verification/verify_engines.py](../../scripts/verification/verify_engines.py).
- [x] Decision API unit test suite `tests/test_decision_api.py` (stdlib core + ASGI FastAPI endpoint tests covering `200`/`401`/`422`/`503`, `NFR-04`, and `DR-04` audit metrics).
- [x] Static `NFR-01` secret scan and `NFR-02` single-file checks in [tests/test_policy_conformance.py](../../tests/test_policy_conformance.py).
- [x] End-to-end Decision API conformance & evidence exporter `scripts/verification/verify_conformance.py` (`FR-01`..`FR-07`, `NFR-04`).
- [x] Fair HTTP latency benchmark runner `scripts/verification/benchmark_engines.py` (`100` warm-up + `1,000` rounds × 15 cases = `15,000` req/engine, exporting `raw_latencies.csv.gz`, `summary.json`, and `benchmark_report.md`).

---

### Part 4 — Live Experiments, Evidence Collection & Clean Rebuild (`reports/evidence/`)

- [x] Pass all host-side test suites (`bash scripts/check-compose.sh`, `bash scripts/run-tests.sh`).
- [x] Start the 4-service authorization stack (`keycloak`, `opa`, `cedar`, `decision-api`) and verify `GET /health` reports 3/3 healthy.
- [x] Execute `scripts/verification/verify_conformance.py --export-evidence` and export verified evidence for `FR-01`..`FR-07` and `NFR-04` (15/15 matched across all 3 engines, 45/45 audit records, 0 `NFR-04` violations).
- [x] Execute `scripts/verification/benchmark_engines.py --export-evidence` and save real `FR-08` measurements (45,000 requests, 0 errors).
- [x] Save static review evidence for `NFR-01` (`reports/evidence/NFR-01/review.md`) and `NFR-02` (`reports/evidence/NFR-02/review.md`).
- [ ] Run clean-volume rebuild rehearsal (`docker compose down -v` → rebuild per `README.md` → conformance 100% pass) and save transcript to `reports/evidence/NFR-03/rebuild_log.md`.

---

### Part 5 — Formal Documentation, Comparison & Acceptance Sign-Off (`docs/`, `reports/`, `README.md`)

- [x] Author [docs/architecture/authorization-design.md](../architecture/authorization-design.md) (`IF-01..05`, `DR-01..04`, 3-engine mapping, `CT02`/`CT06`, `FR-08`, `NFR-01..04`).
- [x] Author [docs/verification/requirements-traceability.csv](../verification/requirements-traceability.csv) covering all 21 IDs (`FR-01..08`, `NFR-01..04`, `IF-01..05`, `DR-01..04`).
- [x] Author [reports/engine-comparison.md](../../reports/engine-comparison.md) (qualitative matrix & HD Section 14 references; sync live `FR-08` metrics from `summary.json`).
- [x] Author [reports/acceptance-checklist.md](../../reports/acceptance-checklist.md) per HD Section 11 (finalize sign-off checkboxes after `NFR-03` rebuild rehearsal).
- [x] Synchronize all repository guides ([README.md](../../README.md), [system-overview.md](../architecture/system-overview.md), [testing-guide.md](../verification/testing-guide.md), [infrastructure/README.md](../../infrastructure/README.md), [src/README.md](../../src/README.md)).

---

### Part 6 — Optional Moodle lab and research proposals

- [x] **KC-5** Verify the public `k6-moodle` PKCE client and all six lab sign-ins through the [Moodle login form](../../src/keycloak/themes/moodle/login/login.ftl).
- [x] **KC-6** Check access to course pages and edit forms using [auth_k6](../../src/moodle/auth/k6/classes/course_access.php).
- [ ] Evaluate event observers and session revocation separately if proposed for a later phase.
- [ ] **PostgreSQL Storage & Control Dashboard:** Add `authz-db` (`authz_decisions`, `moodle_events`, `session_audit_actions`) and live `/dashboard` UI.
- [ ] **Research Extensions (HD Section 13):** Cedar formal policy analysis vs. case-based testing; unified LMS + Curriculum + VLE authorization architecture.

---

## 4. HD Section 12 Pitfalls & SRS 4.1 Acceptance Checklist

### Preventing the 4 Common Pitfalls (HD Section 12)

- [x] No unfair in-process Cedar vs. HTTP Keycloak latency comparison (all 3 engines run as independent HTTP services behind the same Decision API, reporting `engine_latency_ms` and `latency_ms` separately).
- [x] Single shared `data/sample/cases.yaml` across the entire repository (`NFR-02`).
- [x] Neutral, non-leaking denial reasons verified automatically across all 3 engines (`NFR-04` — 36/36 deny checks, 0 violations).
- [x] No legacy Keycloak JavaScript policies (100% declarative Pure JSON Roles/Resources/Scopes/Permissions).

### Seven Final Acceptance Criteria (SRS 4.1 & HD Section 11 → `reports/acceptance-checklist.md`)

- [x] **SRS 4.1-1:** `FR-01`..`FR-05` match 100% across all three engines (`FR-06`).
- [x] **SRS 4.1-2:** JSONL audit log recorded for every API call (`FR-07`, `DR-04`).
- [x] **SRS 4.1-3:** `p95` latency measured across all three engines with identical iterations and host specs (`FR-08`).
- [ ] **SRS 4.1-4:** `README.md` clean-machine rebuild verified and logged (`NFR-03`).
- [ ] **General 1:** Clean-machine rebuild transcript with pinned tool versions (`NFR-03`).
- [x] **General 2:** Requirements traceability matrix `docs/verification/requirements-traceability.csv` covers all `FR`/`NFR`/`IF`/`DR` IDs (21/21).
- [x] **General 3:** Zero secrets, real user data, or production system URLs in the repository (`NFR-01`).
