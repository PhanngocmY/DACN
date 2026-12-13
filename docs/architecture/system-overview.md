# System Overview

This document describes the architectural organization, service topology, data flow, and security boundaries of the **Academic Zero-Trust Authorization Platform** (SRS-TTTN-K6).

---

## 1. Architectural Principles

1. **Shared Domain and Decision Cases (`NFR-02`)**
   - Moodle, OPA and Cedar read [data/sample/data.json](../../data/sample/data.json). Keycloak combines [realm roles](../../infrastructure/keycloak/config/realm-template.json) with permissions declared in [policies/keycloak/](../../policies/keycloak/README.md), with host-side tests checking their alignment with the domain data.
   - All three engines use the same [15-case decision table](../../data/sample/cases.yaml) for conformance.
2. **Strict Separation of Concerns**
   - `policies/` contains Rego rules, Cedar schema and policies, and declarative Keycloak JSON.
   - `src/` contains runtime application code (Cedar Rust HTTP service, Decision API gateway, optional Moodle auth_k6 plugin).
   - `infrastructure/` contains Docker Compose definitions, `.env.example` templates, and operational scripts such as the Keycloak realm renderer and Moodle lab management script.
   - `tests/` covers API behavior, policies, Compose, Moodle and repository layout. `scripts/verification/` contains the live comparison and benchmark runners.
3. **Zero Production Coupling (`NFR-01`)**
   - Authorization services bind to `127.0.0.1` by default. Moodle publishes only its gateway on the configured host interfaces.
   - Databases (`moodle/db`, `keycloak/db`) live strictly on `internal: true` backend networks with zero host port exposure.
   - No real user data, production Keycloak URLs, or plaintext credentials are committed to Git.
4. **Fair Latency Comparison (`FR-08`)**
   - All three engines expose independent HTTP decision endpoints (`Keycloak :8081`, `OPA :8181`, `Cedar :8182`) rather than comparing an in-process library against remote HTTP services.
   - Operational errors (timeouts, HTTP 5xx, unreachable containers) are explicitly surfaced as errors and never silently coerced into policy `deny`.

---

## 2. High-Level Topology

The diagram below describes the standalone labs. The [integrated profile](../guides/moodle-sso.md) has separate volumes and [its own network diagram](moodle-keycloak.svg).

```mermaid
flowchart TB
    subgraph Fixtures["Shared Read-Only Data (data/sample/)"]
        DataJSON["data.json\n(6 users, 2 syllabi, 2 courses)"]
        CasesYAML["cases.yaml\n(15 expected decisions)"]
    end

    Runner["Conformance & Benchmark Runners\n(scripts/verification/verify_conformance.py, benchmark_engines.py)"]
    CasesYAML --> Runner
    Runner -->|"IF-01: POST /v1/authorize\n127.0.0.1:8000"| API["Decision API (FastAPI)\n:8000 (IF-01, IF-05)\nread-only + JSONL audit"]

    subgraph Engines["Isolated Policy Engine Stacks (authz_net)"]
        KC["Keycloak 26.4.7\n:8081 (IF-02 UMA)\n+ PostgreSQL 16 (internal)"]
        OPA["OPA 1.9.0-static\n:8181 (IF-03 Rego)\nread-only + server.rego"]
        Cedar["Cedar Rust Service\n:8182 (IF-04 Cedar v4)\nread-only + non-root"]
    end

    KCSource["Keycloak realm template + authorization settings"] --> KCRender["render_realm.py + local .env"]
    KCRender -->|"generated realm JSON, imported on first startup"| KC
    DataJSON -->|"read-only bind"| OPA
    DataJSON -->|"read-only bind -> Entities"| Cedar

    API -->|"UMA Ticket Decision"| KC
    API -->|"POST /v1/data/k6/authz/decision"| OPA
    API -->|"POST /v1/authorize"| Cedar

    subgraph LMS["Moodle LMS Lab (LAN gateway :8080)"]
        GW["Nginx Gateway\nread-only :8080"] --> Moodle["Moodle 4.5.8 + Cron\n(internal)"] --> PG["PostgreSQL 16\n(internal)"]
    end
    DataJSON -->|"users and enrolments at seed time"| Moodle
    CourseContent["data/moodle/"] -->|"catalog and learning plan"| Moodle
```

---

## 3. Component Responsibilities

| Layer               | Directory                                                                | Responsibility                                                                                                                                        | Current Status       |
| :------------------ | :----------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------- |
| **Domain Data**     | `data/sample/`                                                           | Canonical lab users, syllabi, courses, and 15 expected cases.                                                                                         | Complete (immutable) |
| **Keycloak Engine** | `policies/keycloak/`, `infrastructure/keycloak/`                         | Authorization settings and the realm template in `infrastructure/keycloak/config/` + PostgreSQL-backed Keycloak 26.4.7 evaluating UMA Ticket decisions. | Complete             |
| **OPA Engine**      | `policies/opa/`, `infrastructure/opa/`                                   | Rego v1 policy (`authz.rego`), API surface lockdown (`server.rego`), unit tests (`authz_test.rego`), hardened OPA container.                          | Complete             |
| **Cedar Engine**    | `policies/cedar/`, `src/cedar-service/`, `infrastructure/cedar-service/` | Strict Cedar schema + annotated policies, Rust/Axum HTTP service with startup validation and `cargo test` suite.                                      | Complete             |
| **Moodle Lab**      | `infrastructure/moodle/`                                                 | Bilingual LMS lab environment mirroring the 6 users and 2 courses (`LMS-ATTT01`, `LMS-GT01`).                                                         | Complete             |
| **Decision API**    | `src/decision-api/`, `infrastructure/decision-api/`                      | Unified `IF-01` / `IF-05` FastAPI gateway with dual JWT/lab auth, JSONL audit logging (`FR-07`) and `p50/p95/p99` metrics (`FR-08`).                  | Complete             |
| **Moodle Plugin**   | `src/moodle/`                                                            | Optional Moodle hook calling Decision API for runtime enforcement.                                                                                    | Optional lab  |

---

## 4. Security & Hardening Standards

- **Configuration Management**: Every stack defines all configurable parameters (bind IP, port, hostname, image tag, database name/user, admin user/email, secret placeholders) in `.env.example`. Running `configure` generates a private `.env` with mode `0600` and never overwrites an existing `.env`.
- **Container Hardening**:
  - `security_opt: [no-new-privileges:true]` on every container across all 4 stacks.
  - `logging: json-file` with `max-size: 10m`, `max-file: "3"` on every container.
  - `read_only: true` and `cap_drop: [ALL]` on stateless services (`decision-api`, `opa`, `cedar`, `moodle/gateway`).
  - OPA runs with `--authorization=basic` and `policies/opa/server.rego` so only `GET /health` and `POST /v1/data/k6/authz/decision` are reachable (raw data reads and policy mutations are blocked).
- **Safe Denial Reasons (`NFR-04`)**: Denial responses use generic, neutral reason codes (`DENY_POLICY_REJECTED`, `DENY_UNKNOWN_SUBJECT`, `DENY_UNKNOWN_RESOURCE`) and never expose other users' usernames, faculties, or enrolment lists.
