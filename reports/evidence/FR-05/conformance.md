# Test Evidence: FR-05

- **Run timestamp (UTC):** `2026-12-11T03:13:41.854548Z`
- **Target endpoint (`IF-01`):** `http://127.0.0.1:8000/v1/authorize`
- **Shared test suite (`NFR-02`):** `data/sample/cases.yaml`

| Case ID | Requirement | Subject | Action | Resource | Expected | Keycloak | OPA | Cedar | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `LM05` | FR-05 | `gv_cntt_01` | `view` | `course:LMS-ATTT01` | `allow` | `allow` | `allow` | `allow` | **PASS** |
| `LM06` | FR-05 | `gv_cntt_01` | `edit` | `course:LMS-ATTT01` | `allow` | `allow` | `allow` | `allow` | **PASS** |
| `LM07` | FR-05 | `gv_cntt_01` | `view` | `course:LMS-GT01` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `LM08` | FR-05 | `gv_toan_01` | `edit` | `course:LMS-ATTT01` | `deny` | `deny` | `deny` | `deny` | **PASS** |

## Per-Engine Decision Details

| Case ID | Engine | Decision | Reason Code | Reason | Latency (ms) | Engine Latency (ms) |
| :--- | :--- | :--- | :--- | :--- | ---: | ---: |
| `LM05` | `keycloak` | `allow` | `ALLOW_POLICY_GRANTED` | Authorization policy allows this operation. | 1.917 | 1.895 |
| `LM05` | `opa` | `allow` | `ALLOW_POLICY_GRANTED` | Authorization policy allows this operation. | 1.376 | 1.357 |
| `LM05` | `cedar` | `allow` | `ALLOW_COURSE_INSTRUCTOR` | Lecturer is assigned as an instructor of this course. | 1.044 | 0.032 |
| `LM06` | `keycloak` | `allow` | `ALLOW_POLICY_GRANTED` | Authorization policy allows this operation. | 2.245 | 2.219 |
| `LM06` | `opa` | `allow` | `ALLOW_POLICY_GRANTED` | Authorization policy allows this operation. | 1.284 | 1.264 |
| `LM06` | `cedar` | `allow` | `ALLOW_COURSE_INSTRUCTOR` | Lecturer is assigned as an instructor of this course. | 0.994 | 0.031 |
| `LM07` | `keycloak` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.895 | 1.875 |
| `LM07` | `opa` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 2.043 | 2.016 |
| `LM07` | `cedar` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.078 | 0.031 |
| `LM08` | `keycloak` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.861 | 1.841 |
| `LM08` | `opa` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 1.195 | 1.177 |
| `LM08` | `cedar` | `deny` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | 0.910 | 0.023 |
