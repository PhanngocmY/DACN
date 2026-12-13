# Authorization Latency Benchmark Report: P50 / P95 / P99 (FR-08)

- **Measurement timestamp (UTC):** `2026-12-11T03:10:27.037872Z`
- **Shared target endpoint (`IF-01`):** `POST http://127.0.0.1:8000/v1/authorize` (HTTP keep-alive, JSONL audit logging enabled)
- **Shared test suite (`NFR-02`):** `data/sample/cases.yaml` (`15` cases)
- **Warm-up:** `100` rounds × `15` cases = `1500` requests/engine *(excluded from results)*
- **Measured workload:** `1000` rounds × `15` cases = `15000` requests/engine *(total `45000` requests)*
- **Keycloak token handling:** Reuses a short-lived in-memory OIDC access token (refreshed 30s before expiry) so the benchmark measures UMA policy evaluation cost rather than repeating PBKDF2 password hashing.
- **Raw benchmark data:** [raw_latencies.csv.gz](./raw_latencies.csv.gz) · [summary.json](./summary.json)

## Benchmark Host Environment

- **Operating System:** `Linux 6.18.67-1-lts (x86_64)`
- **CPU:** `11th Gen Intel(R) Core(TM) i5-11400H @ 2.70GHz` (`12` threads)
- **RAM:** `15.4 GiB`
- **Python / Docker:** `Python 3.14.10` · `Docker version 29.10.1, build c48360f51c`

## 1. End-to-End Decision API Latency (`latency_ms` — primary metric)

| Engine | Valid Samples | Errors | Min (ms) | Mean (ms) | P50 (ms) | P90 (ms) | P95 (ms) | P99 (ms) | Max (ms) | Throughput (req/s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `keycloak` | 15000 | 0 | 1.072 | 3.042 | 1.715 | 2.612 | **19.786** | 22.325 | 43.487 | 257.2 |
| `opa` | 15000 | 0 | 0.813 | 1.015 | 0.955 | 1.202 | **1.401** | 1.794 | 12.361 | 635.9 |
| `cedar` | 15000 | 0 | 0.706 | 0.822 | 0.802 | 0.908 | **0.973** | 1.142 | 17.952 | 748.8 |

## 2. Engine-Only Evaluation Latency (`engine_latency_ms` — isolated metric)

| Engine | Valid Samples | Min (ms) | Mean (ms) | P50 (ms) | P90 (ms) | P95 (ms) | P99 (ms) | Max (ms) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `keycloak` | 15000 | 1.058 | 3.023 | 1.696 | 2.585 | **19.775** | 22.312 | 43.469 |
| `opa` | 15000 | 0.798 | 0.999 | 0.940 | 1.184 | **1.380** | 1.762 | 12.338 |
| `cedar` | 15000 | 0.000 | 0.010 | 0.009 | 0.014 | **0.017** | 0.026 | 0.070 |
