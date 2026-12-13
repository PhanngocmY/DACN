# Three-Engine Authorization Comparison Report: Keycloak, OPA, and Cedar

The [Moodle SSO comparison](reviews/moodle-sso-benchmark.md) measures three authenticated runs with Keycloak introspection and records the course checks separately.

> **Project:** `SRS-TTTN-K6` — Fine-Grained Authorization for LMS and Curriculum Management  
> **Pinned Tool Versions:** Keycloak `26.4.7` (+ PostgreSQL `16-bookworm`), OPA `1.9.0-static`, Cedar Rust (`cedar-policy` v4 / `axum` 0.8), Decision API (FastAPI `0.115.12` / Python `3.12`)

---

## 1. Qualitative Comparison (Expressiveness, Verification, Scaling & Auditability)

| Dimension | Keycloak Authorization Services (`IF-02`) | OPA / Rego v1 (`IF-03`) | Cedar (`IF-04` — Rust HTTP Service) |
| :--- | :--- | :--- | :--- |
| **Policy Paradigm** | RBAC / Scope-Based Permissions (`ENFORCING`) coupled to IdP; cannot dynamically compare `user.khoa == syllabus.khoa` without packaging custom JavaScript Policy JARs | Declarative ABAC / Policy-as-Code (`authz.rego`), reading domain attributes directly from `data.json` | Typed ABAC / ReBAC with strict schema validation (`schema.cedarschema` + `@id`-annotated `policies.cedar`) |
| **Scaling Cost with New Faculties ($N$) / Courses ($M$)** | **$O(N + M)$** — requires creating/regenerating roles, resources, and scope permissions per faculty/course | **$O(1)$ policy rules** — zero Rego changes; update `data.json` only | **$O(1)$ policy rules** — zero Cedar policy changes; update Entity store only |
| **Boundary Cases (`CT06` Primary Faculty, `LM03` Withdrawn)** | Enforced accurately during declarative realm generation (omits `faculty:TOAN:instructor` for `gv_kiem_2khoa` and omits `course:LMS-ATTT01:student` for `sv_huy`) | Expressed directly and transparently (`subject.khoa == syllabus.khoa`, `not input.subject in course.unenrolled`) | Expressed naturally and safely (`principal.khoa == resource.khoa`, rejects conflicting enrolment states on startup in `domain.rs`) |
| **Static Verification & Unit Testing** | JSON referential validation + host-side UMA simulation (`tests/test_policy_conformance.py`) | Strong: `opa check --strict` and `opa test` (`policies/opa/authz_test.rego`) | Strongest static type safety: `Validator` (`ValidationMode::Strict`) at startup + Rust `cargo test` |
| **Denial Reason Granularity (`NFR-04`)** | Coarse (`200 {"result": true}`, `403 access_denied`, `400 invalid_resource`, `invalid_grant`); does not expose matched policy names | Flexible (custom safe `decision` / `reason_code` payloads) | Excellent: exposes `determining_policies` by `@id`, enabling exact rule traceability and safe reason codes |
| **Operations & Footprint** | Heaviest (JVM + PostgreSQL 16, ~20–40s startup; `--import-realm` applies only to empty DB or requires Admin API) | Very lightweight (~30 MB RAM, static binary, <1s startup, API surface locked by `server.rego`) | Very lightweight (native Rust binary, <1s startup, `read_only: true`, zero external DB) |
| **Recommended Real-World Role** | Best as **IdP / SSO Identity & Session Plane** (OIDC/OAuth2, MFA, Single Logout) | Excellent **central ABAC Policy Decision Point (PDP)** across heterogeneous university systems | Excellent **high-throughput, strongly typed PDP** with formal policy analysis capabilities |

---

## 2. Quantitative Latency Benchmark (`FR-08` — `p50 / p95 / p99`, `HD §12`)

> **Measurement scope (`HD §12` & [Cedar Review](reviews/cedar-architecture-review.md)):** Per `HD §12`, cross-engine comparisons MUST use the identical caller-side end-to-end HTTP clock (`client_ms`) and stratify the 14 known-subject cases separately from unknown-subject boundary `LM09`. Do **not** divide `engine_latency_ms` across engines (Cedar measures in-process Rust `is_authorized()`, whereas OPA/Keycloak measure HTTP calls).

### Standardized Test Conditions
- **Fair HTTP Topology:** All three engines (`keycloak`, `opa`, `cedar`) run as independent HTTP services on the internal `authz_net` Docker network and are called through the exact same Decision API (`POST http://127.0.0.1:8000/v1/authorize`).
- **Workload:** `100` warm-up rounds (`1,500` req/engine, excluded) + `1,000` measurement rounds × 15 cases = **`15,000` requests/engine** (`45,000` total requests) with JSONL audit logging enabled.
- **Host Environment:** Linux `6.18.67-1-lts` (x86_64), Intel Core i5-11400H @ 2.70GHz (12 threads), 15.4 GiB RAM, Docker `29.10.1`, Python `3.14.10`.
- **Source Artifacts:** [benchmark_report.md](evidence/FR-08/benchmark_report.md) · [summary.json](evidence/FR-08/summary.json) · [raw_latencies.csv.gz](evidence/FR-08/raw_latencies.csv.gz).

### 2a. Primary Apples-to-Apples Metric: Caller End-to-End Latency (`client_ms`)

| Engine | Samples | Errors | 15-Case P50 (ms) | 15-Case P95 (ms) | 14 Known-Subject P95 (ms) | `LM09` Unknown-Subject P95 (ms) | `LM09` in Slowest 5% Tail | Throughput (req/s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `keycloak` | 15,000 | 0 | 2.508 | **20.694** | **3.525** | 24.936 | 750 / 750 | 257.17 |
| `opa` | 15,000 | 0 | 1.458 | **2.040** | **2.043** | 1.981 | — | 635.89 |
| `cedar` | 15,000 | 0 | 1.277 | **1.533** | **1.533** | 1.510 | — | 748.83 |

### 2b. Diagnostic Timings Only (Non-Comparable Clocks — `HD §12`)

| Engine | API Adapter P50 (ms) | API Adapter P95 (ms) | Engine Diagnostic P95 (ms) | Timer Scope |
| :--- | ---: | ---: | ---: | :--- |
| `keycloak` | 1.715 | 19.786 | 19.775 | HTTP UMA call (known subjects) or `/token` rejection (`LM09`) |
| `opa` | 0.955 | 1.401 | 1.380 | HTTP round-trip to OPA `/v1/data/k6/authz/decision` |
| `cedar` | 0.802 | 0.973 | 0.017 | In-process Rust `is_authorized()` only (excludes HTTP/JSON) |

### Key Takeaways (Methodologically Bounded)
- **Why `LM09` must be separated when reading `p95`:** `LM09` (`khach_la`, unknown subject) is `1/15 = 6.67%` of all requests, exceeding the `5%` tail threshold (`750` samples). In the archived run, **all 750/750 slowest Keycloak requests were `LM09` password-grant rejections (~24.9 ms)** occurring before UMA evaluation.
- **Steady-state comparison (14 known-subject cases, `client_ms` `p95`):** **Cedar** achieves `1.533 ms`, **OPA** `2.043 ms` (~1.33× Cedar), and **Keycloak UMA** `3.525 ms` (~2.30× Cedar) over the identical HTTP API path.
- **Full 15-case workload (`client_ms` `p95`):** Including `LM09` shifts Keycloak's combined `p95` to `20.694 ms` while Cedar (`1.533 ms`) and OPA (`2.040 ms`) remain flat because unknown principals do not trigger password-hashing round-trips.
- **Validity bounds:** Archived measurements ran in fixed sequential engine order on loopback `lab_subject` mode; future benchmark runs via `scripts/verification/benchmark_engines.py` default to rotated round ordering (`--order-mode rotated`) and report stratified `client_ms` directly.

---

## 3. References (HD Section 14)

1. IT Department, *"Fine-Grained Authorization for LMS and Curriculum Management: Keycloak, OPA, and Cedar,"* Software Requirements Specification `SRS-TTTN-K6`, Version 0.9, October 25, 2026.
2. V. C. Hu et al., *"Guide to Attribute Based Access Control (ABAC) Definition and Considerations,"* NIST SP 800-162, 2014.
3. Open Policy Agent, *"Policy Language (Rego)."* [Online]. Available: https://www.openpolicyagent.org/docs/latest/policy-language/ (accessed December 11, 2026).
4. J. W. Cutler et al., *"Cedar: A new language for expressive, fast, safe, and analyzable authorization,"* Proc. ACM Program. Lang., vol. 8, OOPSLA1, 2024.
5. Keycloak, *"Authorization Services Guide."* [Online]. Available: https://www.keycloak.org/docs/latest/authorization_services/ (accessed December 11, 2026).
6. ISO/IEC/IEEE, *"ISO/IEC/IEEE 29148:2018 — Systems and software engineering — Life cycle processes — Requirements engineering,"* 2018.
