# Evidence Review: Single Shared Test Suite (`NFR-02`)

> **Verification Method (SRS 3.4):** Source code review + automated host-side tests  
> **Review Date:** 2026-12-11

## 1. Single Canonical Source of Test Cases

The entire repository contains **exactly one `cases.yaml` file** at [data/sample/cases.yaml](../../../data/sample/cases.yaml) (15 cases: 5 `allow`, 10 `deny`). No per-engine duplicates or separate test tables exist.

## 2. Components Reading `data/sample/cases.yaml`

| Component | Path | Read Mechanism |
| :--- | :--- | :--- |
| Shared verification helpers | [scripts/verification/support.py](../../../scripts/verification/support.py) | `CASES_PATH = REPO_ROOT / "data" / "sample" / "cases.yaml"` |
| Offline simulation & NFR tests | [tests/test_policy_conformance.py](../../../tests/test_policy_conformance.py) | `load_cases()` + `test_single_shared_cases_yaml_nfr02` |
| Direct 3-engine verification | [scripts/verification/verify_engines.py](../../../scripts/verification/verify_engines.py) | `load_cases()` for `keycloak`, `opa`, and `cedar` |
| `IF-01` cross-engine conformance | [scripts/verification/verify_conformance.py](../../../scripts/verification/verify_conformance.py) | `load_cases()` for `keycloak`, `opa`, and `cedar` via `POST /v1/authorize` |
| `FR-08` latency benchmark | [scripts/verification/benchmark_engines.py](../../../scripts/verification/benchmark_engines.py) | `load_cases()` across all 3 engines in identical case order |
| Cedar Rust unit tests | [src/cedar-service/src/main.rs](../../../src/cedar-service/src/main.rs) | Reads `../../data/sample/cases.yaml` directly in `shared_cases_match_expected` |

## 3. Automated Verification

```bash
python3 -m unittest tests/test_policy_conformance.py -v
```

- `test_single_shared_cases_yaml_nfr02` asserts `list(REPO_ROOT.rglob('cases.yaml')) == ['data/sample/cases.yaml']` with zero exceptions.
