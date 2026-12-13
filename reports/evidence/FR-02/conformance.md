# Test Evidence: FR-02

- **Run timestamp (UTC):** `2026-12-11T03:13:41.854548Z`
- **Target endpoint (`IF-01`):** `http://127.0.0.1:8000/v1/authorize`
- **Shared test suite (`NFR-02`):** `data/sample/cases.yaml`

| Case ID | Requirement | Subject | Action | Resource | Expected | Keycloak | OPA | Cedar | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `CT03` | FR-02 | `gv_cntt_01` | `edit` | `syllabus:DC-TOAN-001` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `CT04` | FR-02 | `gv_toan_01` | `edit` | `syllabus:DC-CNTT-001` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `CT05` | FR-02 | `sv_01` | `edit` | `syllabus:DC-CNTT-001` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `CT06` | FR-02 (boundary: primary faculty only — lecturer rule confirmed) | `gv_kiem_2khoa` | `edit` | `syllabus:DC-TOAN-001` | `deny` | `deny` | `deny` | `deny` | **PASS** |

## Per-Engine Decision Details

| Case ID | Engine | Decision | Reason Code | Reason | Latency (ms) | Engine Latency (ms) |
| :--- | :--- | :--- | :--- | :--- | ---: | ---: |
| `CT03` | `keycloak` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.701 | 1.683 |
| `CT03` | `opa` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.194 | 1.178 |
| `CT03` | `cedar` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 0.881 | 0.027 |
| `CT04` | `keycloak` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.633 | 1.615 |
| `CT04` | `opa` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.194 | 1.177 |
| `CT04` | `cedar` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.012 | 0.026 |
| `CT05` | `keycloak` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.638 | 1.621 |
| `CT05` | `opa` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.114 | 1.098 |
| `CT05` | `cedar` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.059 | 0.049 |
| `CT06` | `keycloak` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.906 | 1.885 |
| `CT06` | `opa` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.429 | 1.411 |
| `CT06` | `cedar` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.073 | 0.036 |
