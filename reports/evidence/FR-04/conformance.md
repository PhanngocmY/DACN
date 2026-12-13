# Test Evidence: FR-04

- **Run timestamp (UTC):** `2026-12-11T03:13:41.854548Z`
- **Target endpoint (`IF-01`):** `http://127.0.0.1:8000/v1/authorize`
- **Shared test suite (`NFR-02`):** `data/sample/cases.yaml`

| Case ID | Requirement | Subject | Action | Resource | Expected | Keycloak | OPA | Cedar | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `LM02` | FR-04 | `sv_02` | `view` | `course:LMS-ATTT01` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `LM03` | FR-04 (boundary: enrollment canceled) | `sv_huy` | `view` | `course:LMS-ATTT01` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `LM04` | FR-04 (students cannot edit content) | `sv_01` | `edit` | `course:LMS-ATTT01` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `LM09` | Boundary: unknown subject -> default deny | `khach_la` | `view` | `course:LMS-ATTT01` | `deny` | `deny` | `deny` | `deny` | **PASS** |

## Per-Engine Decision Details

| Case ID | Engine | Decision | Reason Code | Reason | Latency (ms) | Engine Latency (ms) |
| :--- | :--- | :--- | :--- | :--- | ---: | ---: |
| `LM02` | `keycloak` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.913 | 1.889 |
| `LM02` | `opa` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.452 | 1.431 |
| `LM02` | `cedar` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.009 | 0.027 |
| `LM03` | `keycloak` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 2.030 | 2.011 |
| `LM03` | `opa` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.253 | 1.236 |
| `LM03` | `cedar` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 0.962 | 0.041 |
| `LM04` | `keycloak` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.957 | 1.934 |
| `LM04` | `opa` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.233 | 1.213 |
| `LM04` | `cedar` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.216 | 0.035 |
| `LM09` | `keycloak` | `deny` | `DENY_UNKNOWN_SUBJECT` | Subject does not exist or is invalid in the system. | 21.231 | 21.219 |
| `LM09` | `opa` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.298 | 1.279 |
| `LM09` | `cedar` | `deny` | `DENY_UNKNOWN_SUBJECT` | Subject does not exist or is invalid in the system. | 0.917 | 0.000 |
