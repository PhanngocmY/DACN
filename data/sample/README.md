# Sample Lab Dataset — SRS-TTTN-K6: Fine-Grained Authorization for LMS and Curriculum Management

> All records in this directory are synthetic fixtures generated with a fixed seed. No real individuals, organizations, or production systems are used (`NFR-01`).

## Purpose

Provides the shared canonical domain dataset (users, two-faculty syllabi, and two LMS courses) and the single shared test-case decision table evaluated by all three authorization engines (`NFR-02`). Starter reference files live in `data/examples/`, while executable policies live in [policies/](../../policies/README.md).

## File Inventory

| File         | Contents                                                                          | Requirements               |
| :----------- | :-------------------------------------------------------------------------------- | :------------------------- |
| `data.json`  | Canonical domain dataset loaded by OPA, Cedar, and Moodle fixtures                | `DR-01`..`DR-03`           |
| `cases.yaml` | 15 shared test cases with expected allow/deny outcomes (including boundary cases) | `FR-01`..`FR-06`, `NFR-02` |

Additional reference fixtures live in `data/examples/`: [Cedar entities](../examples/cedar-entities.json) (used in Rust unit tests), [sample Cedar policies](../examples/cedar-policies.cedar), and the [starter Keycloak realm](../examples/keycloak-realm.json).

## Usage

1. **Keycloak** consumes the [declarative JSON policy sources](../../policies/keycloak/README.md). The renderer documented in the [Keycloak setup guide](../../infrastructure/keycloak/README.md) produces `infrastructure/keycloak/.runtime/import/k6-lab-realm.json`, which Docker Compose mounts read-only into the container import path.
2. **OPA** loads policies from `policies/opa/` and domain data from `data/sample/data.json`. See the [OPA setup guide](../../infrastructure/opa/README.md).
3. **Cedar** loads its schema and policies from `policies/cedar/` and compiles Cedar entities from `data/sample/data.json` on startup. See the [Cedar setup guide](../../infrastructure/cedar-service/README.md).
4. Shared host and live verification suites read `cases.yaml` and evaluate all three engines. See the [test guide](../../tests/README.md).

## Expected Verification Outcomes

| Check                             | Expected Result                                                                                |
| :-------------------------------- | :--------------------------------------------------------------------------------------------- |
| Total cases                       | 15 (`5 allow`, `10 deny`)                                                                      |
| All three engines on `cases.yaml` | Identical outcome on every case (`FR-06`); any mismatch must fail the run and report the cause |
| `CT06` (dual-faculty lecturer)    | `deny` for secondary faculty (`khoa_phu`)                                                      |
| `LM09` (unknown subject)          | `deny` across all three engines (default-deny)                                                 |
