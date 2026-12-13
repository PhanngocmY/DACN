# Project Acceptance Self-Check (`SRS 4.1` & `HD Section 11`)

> **Project:** Fine-Grained Authorization for LMS and Curriculum Management: Keycloak, OPA, and Cedar (`SRS-TTTN-K6` v0.9)  
> **Team:** Group 6 — Phan Ngoc My, Ngo Duc Vuong  
> **Status Note:** Conformance (`FR-01`..`FR-07`, `NFR-04`), latency benchmark (`FR-08`, 45,000 requests, 0 errors), and static reviews (`NFR-01`, `NFR-02`, traceability matrix) have verified evidence on disk. Clean-machine rebuild rehearsal (`NFR-03`) remains unchecked (`☐`) until `reports/evidence/NFR-03/rebuild_log.md` is recorded.

| Code | Acceptance Criterion | Evidence Path | Status |
| :--- | :--- | :--- | :---: |
| `SRS 4.1-1` | Cases `FR-01` through `FR-05` match 100% across all three policy engines (`FR-06`). | [FR-01](evidence/FR-01/conformance.md) .. [FR-05](evidence/FR-05/conformance.md), [FR-06 Matrix](evidence/FR-06/conformance_matrix.md) | ☑ |
| `SRS 4.1-2` | Structured JSONL audit log recorded for every Decision API call (`FR-07`, `DR-04`). | [decisions.jsonl](evidence/FR-07/decisions.jsonl), [audit_verification.md](evidence/FR-07/audit_verification.md) | ☑ |
| `SRS 4.1-3` | `p95` latency measured for all three engines on identical iterations with iteration count and host specs (`FR-08`). | [benchmark_report.md](evidence/FR-08/benchmark_report.md), [summary.json](evidence/FR-08/summary.json), [raw_latencies.csv.gz](evidence/FR-08/raw_latencies.csv.gz) | ☑ |
| `SRS 4.1-4` | `README.md` rebuilds the lab cleanly on a fresh machine (`NFR-03`). | [README.md](../README.md), `reports/evidence/NFR-03/rebuild_log.md` *(pending rehearsal log)* | ☐ |
| `General 1` | `README.md` rebuilds on a clean machine and documents pinned tool versions. | [README.md](../README.md), `reports/evidence/NFR-03/rebuild_log.md` *(pending rehearsal log)* | ☐ |
| `General 2` | Traceability matrix `docs/verification/requirements-traceability.csv` covers all `FR`/`NFR` (plus `IF`/`DR`). | [requirements-traceability.csv](../docs/verification/requirements-traceability.csv) (21/21 IDs) | ☑ |
| `General 3` | Zero secrets, real user data, or production system URLs in the repository (`NFR-01`, `NFR-02`, `NFR-04`). | [NFR-01](evidence/NFR-01/review.md), [NFR-02](evidence/NFR-02/review.md), [NFR-04](evidence/NFR-04/nfr04_verification.md) | ☑ |

## Verification & Clean Rebuild Command Sequence

The commands below export to separate directories under `reports/runs/`. Review and retain results using the [evidence guide](evidence/README.md). Perform volume resets only in a disposable project. They delete persisted lab data.

```bash
# 1. Validate all Compose stacks and prepare Keycloak lab secrets + rendered realm
bash scripts/check-compose.sh
python3 infrastructure/keycloak/scripts/render_realm.py prepare

# 2. Start all 4 authorization services (Keycloak, OPA, Cedar, Decision API)
docker compose up -d --build --wait

# 3. Run 15-case conformance + FR-07 audit + NFR-04 checks and export evidence
python3 scripts/verification/verify_conformance.py --wait --export-evidence

# 4. Run fair p50/p95/p99 latency benchmark (100 warm-up + 1,000 rounds x 15 cases)
python3 scripts/verification/benchmark_engines.py --warmup-rounds 100 --rounds 1000 --export-evidence

# 5. Clean-volume rebuild rehearsal (NFR-03) -> save transcript to reports/evidence/NFR-03/rebuild_log.md
docker compose down -v
docker compose up -d --wait
python3 scripts/verification/verify_conformance.py --wait
```
