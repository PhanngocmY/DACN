# Test Evidence: FR-01

- **Run timestamp (UTC):** `2026-12-11T03:13:41.854548Z`
- **Target endpoint (`IF-01`):** `http://127.0.0.1:8000/v1/authorize`
- **Shared test suite (`NFR-02`):** `data/sample/cases.yaml`

| Case ID | Requirement | Subject | Action | Resource | Expected | Keycloak | OPA | Cedar | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `CT01` | FR-01 | `gv_cntt_01` | `edit` | `syllabus:DC-CNTT-001` | `allow` | `allow` | `allow` | `allow` | **PASS** |
| `CT02` | FR-01 | `gv_cntt_01` | `view` | `syllabus:DC-CNTT-001` | `allow` | `allow` | `allow` | `allow` | **PASS** |

## Per-Engine Decision Details

| Case ID | Engine | Decision | Reason Code | Reason | Latency (ms) | Engine Latency (ms) |
| :--- | :--- | :--- | :--- | :--- | ---: | ---: |
| `CT01` | `keycloak` | `allow` | `ALLOW_POLICY_GRANTED` | Authorization policy allows this operation. | 2.552 | 2.524 |
| `CT01` | `opa` | `allow` | `ALLOW_POLICY_GRANTED` | Authorization policy allows this operation. | 1.588 | 1.567 |
| `CT01` | `cedar` | `allow` | `ALLOW_SYLLABUS_SAME_FACULTY` | Lecturer belongs to the primary faculty managing this syllabus. | 1.062 | 0.038 |
| `CT02` | `keycloak` | `allow` | `ALLOW_POLICY_GRANTED` | Authorization policy allows this operation. | 1.914 | 1.896 |
| `CT02` | `opa` | `allow` | `ALLOW_POLICY_GRANTED` | Authorization policy allows this operation. | 1.366 | 1.349 |
| `CT02` | `cedar` | `allow` | `ALLOW_SYLLABUS_SAME_FACULTY` | Lecturer belongs to the primary faculty managing this syllabus. | 1.026 | 0.034 |
