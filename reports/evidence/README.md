# Retained evidence

[Current Moodle login and grouped authorization checks](../reviews/moodle-compare.md) cover one gateway and all three engines per request. Older single-engine runs remain archived for comparison.

The [Moodle SSO comparison](../reviews/moodle-sso-benchmark.md) measures three authenticated runs with Keycloak introspection and records the course checks separately.

The requirement directories contain selected results from the synthetic lab. The [acceptance checklist](../acceptance-checklist.md) and [traceability table](../../docs/verification/requirements-traceability.csv) link to these paths.

| Scope | Material |
| --- | --- |
| FR-01 to FR-05 | Per-requirement decisions from the common case table |
| [FR-06](FR-06/conformance_matrix.md) and [FR-07](FR-07/audit_verification.md) | 2026-12-11 comparison, decision IDs and matching audit sample |
| [FR-08](FR-08/benchmark_report.md) | 2026-12-11 raw measurements and summary. See [measurement boundaries](../reviews/cedar-architecture-review.md) before comparing latency. |
| [NFR-01](NFR-01/review.md), [NFR-02](NFR-02/review.md), [NFR-04](NFR-04/nfr04_verification.md) | Isolation, shared cases and denial-reason checks |
| [Earlier SSO portal](moodle-login-2026-12-12/http-checks.txt) | Chrome [desktop](moodle-login-2026-12-12/desktop.png) and [mobile](moodle-login-2026-12-12/mobile.png) captures at port 18080. HTTP checks on Cedar cover six fixture accounts and 16 page access checks. This run used the running lab and does not verify NFR-03. |
| [Cedar review](cedar-review-2026-12-12/matrix.csv) | Additional 2026-12-12 experiment on 48 combinations. Its [audit sample](cedar-review-2026-12-12/audit.jsonl) includes the shared and boundary cases. |

NFR-03 remains pending. Its planned transcript path is `reports/evidence/NFR-03/rebuild_log.md`.

## Integrity checks

Run `sha256sum -c SHA256SUMS` from this directory to compare each retained artifact with the [checksum list](SHA256SUMS). Host tests also detect additions and removals. After reviewing a deliberate change, regenerate the list here with `LC_ALL=C bash -c 'sha256sum */* > SHA256SUMS'`. Keep each artifact directly inside its requirement or dated review directory. Review the checksum diff alongside the actual files.

New exports go to a fresh local directory in `reports/runs/`. Check the test result, timestamps, case count, runtime versions, URLs and data sensitivity before selecting evidence. Keep related matrix and audit exports together. Review raw files for credentials and personal data. Record changes to a retained set with its report and traceability entry in the same revision. Keep local backups and real runtime logs outside this directory.
