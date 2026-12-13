# Deny-Reason Safety Verification Evidence (NFR-04)

- **Run timestamp (UTC):** `2026-12-11T03:13:41.854548Z`
- **Total `deny` responses checked for PII / cross-user data leakage:** `36`
- **Violations detected:** `0`

| Case ID | Engine | Subject | Reason Code | Reason | Violations |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `CT03` | `keycloak` | `gv_cntt_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `CT03` | `opa` | `gv_cntt_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `CT03` | `cedar` | `gv_cntt_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `CT04` | `keycloak` | `gv_toan_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `CT04` | `opa` | `gv_toan_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `CT04` | `cedar` | `gv_toan_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `CT05` | `keycloak` | `sv_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `CT05` | `opa` | `sv_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `CT05` | `cedar` | `sv_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `CT06` | `keycloak` | `gv_kiem_2khoa` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `CT06` | `opa` | `gv_kiem_2khoa` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `CT06` | `cedar` | `gv_kiem_2khoa` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM02` | `keycloak` | `sv_02` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM02` | `opa` | `sv_02` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM02` | `cedar` | `sv_02` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM03` | `keycloak` | `sv_huy` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM03` | `opa` | `sv_huy` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM03` | `cedar` | `sv_huy` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM04` | `keycloak` | `sv_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM04` | `opa` | `sv_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM04` | `cedar` | `sv_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM07` | `keycloak` | `gv_cntt_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM07` | `opa` | `gv_cntt_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM07` | `cedar` | `gv_cntt_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM08` | `keycloak` | `gv_toan_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM08` | `opa` | `gv_toan_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM08` | `cedar` | `gv_toan_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM09` | `keycloak` | `khach_la` | `DENY_UNKNOWN_SUBJECT` | Subject does not exist or is invalid in the system. | `NONE` |
| `LM09` | `opa` | `khach_la` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `LM09` | `cedar` | `khach_la` | `DENY_UNKNOWN_SUBJECT` | Subject does not exist or is invalid in the system. | `NONE` |
| `EDGE01` | `keycloak` | `gv_cntt_01` | `DENY_UNKNOWN_RESOURCE` | Requested resource does not exist or is not authorized. | `NONE` |
| `EDGE01` | `opa` | `gv_cntt_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `EDGE01` | `cedar` | `gv_cntt_01` | `DENY_UNKNOWN_RESOURCE` | Requested resource does not exist or is not authorized. | `NONE` |
| `EDGE02` | `keycloak` | `sv_01` | `DENY_UNKNOWN_RESOURCE` | Requested resource does not exist or is not authorized. | `NONE` |
| `EDGE02` | `opa` | `sv_01` | `DENY_POLICY_REJECTED` | Insufficient permissions to perform this action on the requested resource under the current policy. | `NONE` |
| `EDGE02` | `cedar` | `sv_01` | `DENY_UNKNOWN_RESOURCE` | Requested resource does not exist or is not authorized. | `NONE` |
