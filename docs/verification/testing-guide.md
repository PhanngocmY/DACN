# Testing and Verification Guide

This guide covers every verification layer in the repository, from fast host-side checks (no Docker daemon required) to full runtime conformance across Keycloak, OPA, Cedar, and Moodle using standard `docker compose` commands.

---

## 1. Host-Side Verification (No Running Containers Required)

Run these commands from the repository root after a policy, Rust, or infrastructure change. The script uses the Docker Compose CLI to validate stack configuration and runs the Python suites on the host.

The unified stack uses Docker Compose `v2.32.4` as its verified baseline. Run `bash scripts/check-compose.sh` to validate just the manifests with the shipped templates. The check runs before local credentials or generated realm files exist. See the [portability report](../../reports/reviews/compose-portability-review.md).

```bash
bash scripts/run-tests.sh

# Cedar Rust tests
cargo test --locked --manifest-path src/cedar-service/Cargo.toml
```

---

Run `bash scripts/evaluate.sh --host-only --export-evidence` to include a static sample-data assessment. Each export prints its new directory under `reports/runs/`. See [evidence retention](../../reports/evidence/README.md).

## 2. Policy-Engine Unit Tests (Containerized)

### OPA Rego Unit Tests (`policies/opa/authz_test.rego`)

```bash
docker run --rm \
  -v "$PWD/policies/opa:/policies:ro" \
  -v "$PWD/data/sample/data.json:/data/data.json:ro" \
  openpolicyagent/opa:1.9.0-static test /policies /data/data.json -v
```

### Cedar Snapshot Validation

```bash
docker compose --env-file infrastructure/cedar-service/.env.example -f infrastructure/cedar-service/docker-compose.yml run --rm --no-deps --build cedar --check
```

---

## 3. Live Runtime Conformance (`FR-01` .. `FR-06`)

Start all three policy engines directly with `docker compose`, then execute the shared HTTP conformance runner against [data/sample/cases.yaml](../../data/sample/cases.yaml):

```bash
# Start unified 4-service authorization stack (Keycloak, OPA, Cedar, Decision API)
bash scripts/check-compose.sh
python3 infrastructure/keycloak/scripts/render_realm.py prepare
docker compose up -d --build --wait

# 1. Run direct 3-engine conformance check
python3 scripts/verification/verify_engines.py keycloak opa cedar --wait

# 2. Run Decision API conformance + FR-07 audit + NFR-04 checks and export evidence
python3 scripts/verification/verify_conformance.py --wait --export-evidence

# 3. Run fair p50/p95/p99 benchmark (FR-08) and export evidence
python3 scripts/verification/benchmark_engines.py --warmup-rounds 100 --rounds 1000 --export-evidence

# 4. Run the FastAPI ASGI endpoint tests inside the decision-api container
docker compose run --rm --no-deps \
  -v "$PWD/tests:/tests:ro" -v "$PWD/scripts:/scripts:ro" -v "$PWD/data:/data:ro" \
  decision-api python -m unittest /tests/test_decision_api.py -v
```

Expected output:

```text
keycloak: 15/15 matched
opa: 15/15 matched
cedar: 15/15 matched
```

> [!NOTE]
> `scripts/verification/verify_engines.py` strictly separates transport/engine errors from policy `deny` decisions. Any unreachable service, HTTP 5xx, or unexpected status is reported as an `ERROR` and fails the run with a non-zero exit code.

---

## 4. Moodle LMS Smoke Test

```bash
bash infrastructure/moodle/manage.sh configure
bash infrastructure/moodle/manage.sh demo
```

See [infrastructure/moodle/README.md](../../infrastructure/moodle/README.md) for browser QA steps across `admin`, `gv_cntt_01`, `gv_toan_01`, `sv_01`, `sv_02`, and `sv_huy`.
