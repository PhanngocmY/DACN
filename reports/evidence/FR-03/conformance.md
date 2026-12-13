# Test Evidence: FR-03

- **Run timestamp (UTC):** `2026-12-11T03:13:41.854548Z`
- **Target endpoint (`IF-01`):** `http://127.0.0.1:8000/v1/authorize`
- **Shared test suite (`NFR-02`):** `data/sample/cases.yaml`

| Case ID | Requirement | Subject | Action | Resource | Expected | Keycloak | OPA | Cedar | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `LM01` | FR-03 | `sv_01` | `view` | `course:LMS-ATTT01` | `allow` | `allow` | `allow` | `allow` | **PASS** |

## Per-Engine Decision Details

| Case ID | Engine | Decision | Reason Code | Reason | Latency (ms) | Engine Latency (ms) |
| :--- | :--- | :--- | :--- | :--- | ---: | ---: |
| `LM01` | `keycloak` | `allow` | `ALLOW_POLICY_GRANTED` | Authorization policy allows this operation. | 1.787 | 1.767 |
| `LM01` | `opa` | `allow` | `ALLOW_POLICY_GRANTED` | Authorization policy allows this operation. | 1.328 | 1.308 |
| `LM01` | `cedar` | `allow` | `ALLOW_COURSE_ENROLLED` | Student holds an active enrollment in this course. | 1.090 | 0.041 |
