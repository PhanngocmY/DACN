# Authorization Rules & 3-Engine Matrix

This specification defines the exact authorization rules enforced identically across **Keycloak Authorization Services (`IF-02`)**, **OPA (`IF-03`)**, and **Cedar (`IF-04`)**, mapped to **SRS-TTTN-K6 (`FR-01` .. `FR-06`)**.

---

## 1. Domain Model (`data/sample/data.json`)

### Users (`DR-01`)

| Subject ID      | Role         | Primary Faculty (`khoa`) | Secondary Faculty (`khoa_phu`) | Assigned Courses |
| :-------------- | :----------- | :----------------------- | :----------------------------- | :--------------- |
| `gv_cntt_01`    | `giang_vien` | `CNTT`                   | —                              | `LMS-ATTT01`     |
| `gv_toan_01`    | `giang_vien` | `TOAN`                   | —                              | `LMS-GT01`       |
| `gv_kiem_2khoa` | `giang_vien` | `CNTT`                   | `["TOAN"]`                     | —                |
| `sv_01`         | `sinh_vien`  | `CNTT`                   | —                              | —                |
| `sv_02`         | `sinh_vien`  | `CNTT`                   | —                              | —                |
| `sv_huy`        | `sinh_vien`  | `CNTT`                   | —                              | —                |

### Resources (`DR-02`, `DR-03`)

- **Syllabi (`type: syllabus`)**:
  - `DC-CNTT-001` (`khoa: CNTT`)
  - `DC-TOAN-001` (`khoa: TOAN`)
- **Courses (`type: course`)**:
  - `LMS-ATTT01` (`instructors: [gv_cntt_01]`, `enrolled: [sv_01]`, `unenrolled: [sv_huy]`)
  - `LMS-GT01` (`instructors: [gv_toan_01]`, `enrolled: [sv_02]`, `unenrolled: []`)

---

## 2. Formal Policy Rules (Default-Deny)

Every request `(subject, action, resource)` is **denied by default** unless one of the following rules is explicitly satisfied:

| Rule ID | Resource Type | Action(s)      | Condition for `allow`                                                                                                             | SRS Mapping                |
| :------ | :------------ | :------------- | :-------------------------------------------------------------------------------------------------------------------------------- | :------------------------- |
| **R1**  | `syllabus`    | `edit`, `view` | `subject.role == "giang_vien"` **AND** `subject.khoa == syllabus.khoa` _(primary faculty only; `khoa_phu` does not grant access)_ | `FR-01`, `FR-02`           |
| **R2**  | `course`      | `view`         | `subject.role == "sinh_vien"` **AND** `subject ∈ course.enrolled` **AND** `subject ∉ course.unenrolled`                           | `FR-03`, `FR-04`           |
| **R3**  | `course`      | `view`, `edit` | `subject.role == "giang_vien"` **AND** `subject ∈ course.instructors`                                                             | `FR-05`                    |
| **R4**  | Any           | Any            | Unknown subject (`khach_la`), unknown resource, mismatched resource type, or unsupported action → **`deny`**                      | `FR-04`, `FR-06`, `NFR-04` |

---

## 3. Shared 15-Case Verification Table (`data/sample/cases.yaml`)

| Case ID | Subject         | Action | Resource               | Expected  | Requirement / Boundary Note                                  |
| :------ | :-------------- | :----- | :--------------------- | :-------- | :----------------------------------------------------------- |
| `CT01`  | `gv_cntt_01`    | `edit` | `syllabus:DC-CNTT-001` | **allow** | `FR-01` — Lecturer edits own-faculty syllabus                |
| `CT02`  | `gv_cntt_01`    | `view` | `syllabus:DC-CNTT-001` | **allow** | `FR-01` — Lecturer views own-faculty syllabus                |
| `CT03`  | `gv_cntt_01`    | `edit` | `syllabus:DC-TOAN-001` | **deny**  | `FR-02` — Lecturer blocked on other faculty                  |
| `CT04`  | `gv_toan_01`    | `edit` | `syllabus:DC-CNTT-001` | **deny**  | `FR-02` — Lecturer blocked on other faculty                  |
| `CT05`  | `sv_01`         | `edit` | `syllabus:DC-CNTT-001` | **deny**  | `FR-02` — Student cannot edit syllabus                       |
| `CT06`  | `gv_kiem_2khoa` | `edit` | `syllabus:DC-TOAN-001` | **deny**  | `FR-02` — Boundary: primary faculty (`CNTT`) only            |
| `LM01`  | `sv_01`         | `view` | `course:LMS-ATTT01`    | **allow** | `FR-03` — Enrolled student views course                      |
| `LM02`  | `sv_02`         | `view` | `course:LMS-ATTT01`    | **deny**  | `FR-04` — Unenrolled student blocked                         |
| `LM03`  | `sv_huy`        | `view` | `course:LMS-ATTT01`    | **deny**  | `FR-04` — Boundary: withdrawn (`unenrolled`) student blocked |
| `LM04`  | `sv_01`         | `edit` | `course:LMS-ATTT01`    | **deny**  | `FR-04` — Student cannot edit course content                 |
| `LM05`  | `gv_cntt_01`    | `view` | `course:LMS-ATTT01`    | **allow** | `FR-05` — Assigned instructor views course                   |
| `LM06`  | `gv_cntt_01`    | `edit` | `course:LMS-ATTT01`    | **allow** | `FR-05` — Assigned instructor edits course                   |
| `LM07`  | `gv_cntt_01`    | `view` | `course:LMS-GT01`      | **deny**  | `FR-05` — Unassigned instructor blocked from viewing         |
| `LM08`  | `gv_toan_01`    | `edit` | `course:LMS-ATTT01`    | **deny**  | `FR-05` — Unassigned instructor blocked from editing         |
| `LM09`  | `khach_la`      | `view` | `course:LMS-ATTT01`    | **deny**  | Boundary — Non-existent subject denied by default            |

---

## 4. How Each Engine Expresses the Rules

| Dimension                              | Keycloak (`policies/keycloak/*.json`)                                                             | OPA (`policies/opa/authz.rego`)                                   | Cedar (`policies/cedar/policies.cedar`)                                                           |
| :------------------------------------- | :------------------------------------------------------------------------------------------------ | :---------------------------------------------------------------- | :------------------------------------------------------------------------------------------------ |
| **Paradigm**                           | Native Realm Roles + Resources + Scopes + Scope-Based Permissions (`ENFORCING`)                   | Declarative ABAC / Policy-as-Code (Rego v1)                       | Typed ABAC/ReBAC with static schema validation                                                    |
| **Data Binding**                       | Realm role assignments are declared in `realm-template.json` and included in the generated import | Mounted `data.json` evaluated in-memory                           | Transformed from `data.json` into Cedar `Entities` on startup (`src/cedar-service/src/domain.rs`) |
| **Scaling with New Faculties/Courses** | Requires regenerating/adding roles, resources, and scope permissions ($O(N+M)$)                   | Zero policy changes; update `data.json` only ($O(1)$)             | Zero policy changes; update `data.json` only ($O(1)$)                                             |
| **Static Checks**                      | Host tests check policy references, realm role assignments and enrolment parity with `data.json`  | `opa check --strict` + `opa test`                                 | `cedar_policy::Validator` (`ValidationMode::Strict`) against `schema.cedarschema` at startup      |
| **Role Enforcement Parity**            | Authorization Services evaluates realm roles referenced by resource/scope permissions             | Enforced in Rego (`subject.role == "giang_vien"` / `"sinh_vien"`) | Enforced in `when` clauses (`principal.role == "giang_vien"` / `"sinh_vien"`) and `domain.rs`     |
| **Deny Reason Granularity**            | Coarse UMA `403 access_denied`                                                                    | Safe `DENY_POLICY_REJECTED`                                       | Safe `DENY_UNKNOWN_SUBJECT` / `DENY_UNKNOWN_RESOURCE` / `DENY_POLICY_REJECTED`                    |
