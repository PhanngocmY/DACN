# Starter Bundle Examples (`N06_K6_Phan_quyen` ZIP)

This directory retains the three starter engine examples extracted unchanged from the original assignment archive (`N06_K6_Phan_quyen-20261202T063839Z-1-001.zip`, cataloged in [docs/specifications/originals/README.md](../../docs/specifications/originals/README.md)).

> [!NOTE]
> Files in `data/examples/` are preserved as **read-only reference artifacts** (and unit-test fixtures) from the starter bundle. Live deployments NEVER load policies or placeholder secrets from `data/examples/`; runtime stacks load exclusively from [policies/](../../policies/README.md) and [data/sample/](../sample/README.md).

## Mapping from Original Starter ZIP to Completed SRS/HD Implementation

| Original ZIP File (`N06_K6_Phan_quyen/`) | Extracted Path (Byte-Exact) | Completed SRS / HD Runtime Implementation | Enhancements Completed Beyond Starter Bundle |
| :--- | :--- | :--- | :--- |
| `data.json` | [data/sample/data.json](../sample/data.json) | Mounted read-only by OPA (`IF-03`) and Cedar (`IF-04`); mounted by Moodle for seeding | Kept 100% immutable (`DR-01`..`DR-03`) as the single domain dataset. |
| `cases.yaml` | [data/sample/cases.yaml](../sample/cases.yaml) | Consumed by all verification runners (`NFR-02`, `FR-01`..`FR-06`, `FR-08`) | Kept 100% immutable (`15` shared cases: `5` allow, `10` deny). |
| `realm-k6-lab.json` | [keycloak-realm.json](keycloak-realm.json) | [infrastructure/keycloak/config/realm-template.json](../../infrastructure/keycloak/config/realm-template.json) + [authorization-settings.json](../../policies/keycloak/authorization-settings.json) | Added full UMA resources/scopes/role policies for `FR-01`..`FR-05`; replaced hardcoded lab credentials (`Lab@2026!`, `doi-bi-mat-lab`) with `${KEYCLOAK_*}` placeholders rendered from private `.env` (`NFR-01`). |
| `policies_mau.cedar` | [cedar-policies.cedar](cedar-policies.cedar) | [policies/cedar/schema.cedarschema](../../policies/cedar/schema.cedarschema) + [policies/cedar/policies.cedar](../../policies/cedar/policies.cedar) | Added strict Cedar schema validation (`ValidationMode::Strict`), explicit `@id` rule annotations, explicit role checks on course rules (`FR-03`..`FR-05`), and primary-faculty guard (`CT06`). |
| `cedar_entities.json` | [cedar-entities.json](cedar-entities.json) | Generated dynamically from `data/sample/data.json` by [src/cedar-service/src/domain.rs](../../src/cedar-service/src/domain.rs) | Eliminates entity drift across engines (`NFR-02`) and rejects conflicting `enrolled`/`unenrolled` entries at startup (`LM03`). |

## Integrity Verification

Run the sample-data check to verify that all five extracted files match the original ZIP archive byte-for-byte (when the private ZIP is present locally) and remain consistent with the deployed policies:

```bash
python3 scripts/verification/evaluate_sample_data.py
```
