# Cross-Engine Conformance Matrix on 15 Shared Cases (FR-06)

- **Run timestamp (UTC):** `2026-12-11T03:13:41.854548Z`
- **Target API:** `http://127.0.0.1:8000/v1/authorize`
- **Total matching cases:** **15/15** across **Keycloak**, **OPA**, and **Cedar** (45/45 successful calls, 0 engine errors).

| Case ID | Requirement | Subject | Action | Resource | Expected | Keycloak | OPA | Cedar | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `CT01` | FR-01 | `gv_cntt_01` | `edit` | `syllabus:DC-CNTT-001` | `allow` | `allow` | `allow` | `allow` | **PASS** |
| `CT02` | FR-01 | `gv_cntt_01` | `view` | `syllabus:DC-CNTT-001` | `allow` | `allow` | `allow` | `allow` | **PASS** |
| `CT03` | FR-02 | `gv_cntt_01` | `edit` | `syllabus:DC-TOAN-001` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `CT04` | FR-02 | `gv_toan_01` | `edit` | `syllabus:DC-CNTT-001` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `CT05` | FR-02 | `sv_01` | `edit` | `syllabus:DC-CNTT-001` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `CT06` | FR-02 (boundary: primary faculty only — lecturer rule confirmed) | `gv_kiem_2khoa` | `edit` | `syllabus:DC-TOAN-001` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `LM01` | FR-03 | `sv_01` | `view` | `course:LMS-ATTT01` | `allow` | `allow` | `allow` | `allow` | **PASS** |
| `LM02` | FR-04 | `sv_02` | `view` | `course:LMS-ATTT01` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `LM03` | FR-04 (boundary: enrollment canceled) | `sv_huy` | `view` | `course:LMS-ATTT01` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `LM04` | FR-04 (students cannot edit content) | `sv_01` | `edit` | `course:LMS-ATTT01` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `LM05` | FR-05 | `gv_cntt_01` | `view` | `course:LMS-ATTT01` | `allow` | `allow` | `allow` | `allow` | **PASS** |
| `LM06` | FR-05 | `gv_cntt_01` | `edit` | `course:LMS-ATTT01` | `allow` | `allow` | `allow` | `allow` | **PASS** |
| `LM07` | FR-05 | `gv_cntt_01` | `view` | `course:LMS-GT01` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `LM08` | FR-05 | `gv_toan_01` | `edit` | `course:LMS-ATTT01` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `LM09` | Boundary: unknown subject -> default deny | `khach_la` | `view` | `course:LMS-ATTT01` | `deny` | `deny` | `deny` | `deny` | **PASS** |

## Unknown Resource Boundary Cases

| Case ID | Requirement | Subject | Action | Resource | Expected | Keycloak | OPA | Cedar | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `EDGE01` | FR-02 / NFR-04 (unknown syllabus resource) | `gv_cntt_01` | `edit` | `syllabus:DC-UNKNOWN-999` | `deny` | `deny` | `deny` | `deny` | **PASS** |
| `EDGE02` | FR-04 / NFR-04 (unknown course resource) | `sv_01` | `view` | `course:LMS-UNKNOWN-999` | `deny` | `deny` | `deny` | `deny` | **PASS** |
