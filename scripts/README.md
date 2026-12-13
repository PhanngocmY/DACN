# Verification & Operations Scripts

| Command | Scope |
| :--- | :--- |
| [moodle-sso.sh](moodle-sso.sh) | Runs the [isolated Moodle and Keycloak profile](../docs/guides/moodle-sso.md), verifies login and measures authenticated decisions. |
| `bash scripts/evaluate.sh` | End-to-end verification runner aligned strictly with `SRS §4.1` and `HD §11`: runs host-side tests and 5-file starter ZIP / sample-data checks, starts the Authorization Platform, runs conformance and `FR-08` benchmarking (default 100/1,000 rounds), tears stacks down on exit, and prints the 7-item `SRS §4.1` / `HD §11` checklist summary. Supports `--host-only`, `--quick-benchmark`, `--skip-benchmark`, `--include-moodle`, `--clean-volumes`, `--export-evidence`, and `--keep-up`. |
| `bash scripts/check-compose.sh` | Validates Compose CLI version, root Compose, and all five standalone stacks using `.env.example`. Runs cleanly before generating `.env` or rendering the Keycloak realm. |
| `bash scripts/run-tests.sh` | Runs host-side API/policy, cross-stack Compose infrastructure, and Moodle lab test suites. Requires Python 3 and Docker Compose CLI. |
| `python3 scripts/verification/evaluate_sample_data.py` | Evaluates `data/sample/data.json` and `data/sample/cases.yaml` for schema integrity, SRS oracle consistency, requirement/boundary coverage, fixture alignment, and (with `--live-api`) live 3-engine accuracy and consistency. |
| `python3 scripts/verification/verify_engines.py keycloak opa cedar --wait` | Verifies all 15 shared cases directly against the native HTTP interfaces of Keycloak, OPA, and Cedar. |
| `python3 scripts/verification/verify_conformance.py --wait --export-evidence` | Verifies `FR-01`..`FR-07` and `NFR-04` through the Decision API and exports evidence under `reports/runs/<run>/`. |
| `python3 scripts/verification/benchmark_engines.py --export-evidence` | Measures fair `p50`/`p95`/`p99` latency through the Decision API (`FR-08`) and exports benchmark reports and raw data. |

## Evaluation output

Use `bash scripts/evaluate.sh --host-only --export-evidence` for a local check without starting services. With `--export-evidence`, the orchestrator creates one private `reports/runs/<UTC timestamp>-<unique suffix>/` directory. It places the sample report under `sample-data/` and any live results under `FR-01/` through `FR-08/` and `NFR-04/`. Each standalone export gets a separate directory. [Retained evidence](../reports/evidence/README.md) stays unchanged.

Full evaluation starts and stops the selected stacks. The optional `--clean-volumes` flag deletes stored lab data. To test a running installation without managing its lifecycle, invoke the live HTTP scripts directly. For Rust (`cargo test`), OPA (`opa test`), and Moodle smoke tests, see the [Testing Guide](../docs/verification/testing-guide.md). See also [Live Verification Tools](verification/README.md) and [Repository Layout](../docs/architecture/repository-layout.md).
