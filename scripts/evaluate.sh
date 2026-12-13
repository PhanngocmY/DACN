#!/usr/bin/env bash
# End-to-end verification runner aligned strictly with SRS-TTTN-K6 (§3, §4.1) and HD-TTTN-K6 (§5, §7, §9, §11, §12).
#
# Lifecycle:
#   1. Host-side verification (Compose checks, unit/policy/layout/infrastructure tests)
#   2. Sample data & 5-file starter ZIP verification (DR-01..DR-03, NFR-02, data/examples alignment)
#   3. Containerized policy unit tests (OPA Rego test, Cedar --check)
#   4. Automatic startup (UP) of the Authorization Platform (Keycloak, OPA, Cedar, Decision API)
#   5. Live verification (native 3-engine check, Decision API FR-01..FR-07 + NFR-04,
#      15-case cross-engine comparison, Decision API ASGI tests, FR-08 benchmark)
#   6. Optional Moodle LMS lab verification (--include-moodle)
#   7. Guaranteed automatic teardown (DOWN) via EXIT trap even on error or Ctrl+C,
#      followed by the exact 7-item SRS §4.1 / HD §11 acceptance summary.

set -euo pipefail

REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

HOST_ONLY=0
INCLUDE_MOODLE=0
SKIP_BENCHMARK=0
EXPORT_EVIDENCE=0
CLEAN_VOLUMES=0
KEEP_UP=0
# HD §7 FR-08 standard workload: 100 warm-up + 1,000 measured rounds
BENCHMARK_WARMUP=100
BENCHMARK_ROUNDS=1000
BENCHMARK_ORDER="rotated"

AUTHZ_STARTED=0
MOODLE_STARTED=0
START_EPOCH="$(date +%s)"

# Exact 7 acceptance items from SRS §4.1 & HD §11 (PASS | FAIL | PENDING)
S_41_1="PENDING"
S_41_2="PENDING"
S_41_3="PENDING"
S_41_4="PENDING"
S_GEN_1="PENDING"
S_GEN_2="PENDING"
S_GEN_3="PENDING"

declare -a STAGE_NAMES=()
declare -a STAGE_RESULTS=()
declare -a STAGE_DURATIONS=()

usage() {
    cat <<'EOF'
Usage: bash scripts/evaluate.sh [OPTIONS]

Starts the authorization platform, executes all SRS-TTTN-K6 & HD-TTTN-K6 checks
(including sample data & starter ZIP verification), tears stacks down automatically
on exit, and summarizes the 7 acceptance criteria from SRS §4.1 / HD §11.

Options:
  --host-only              Run only offline host-side tests and static sample-data checks (no Docker daemon).
  --include-moodle         Also start, seed, verify, and tear down the standalone Moodle LMS lab.
  --skip-moodle            Skip the standalone Moodle LMS lab (default).
  --quick-benchmark        Use shorter benchmark (20 warm-up + 100 rounds; leaves SRS 4.1-3 PENDING).
  --skip-benchmark         Skip FR-08 latency benchmark (leaves SRS 4.1-3 PENDING).
  --benchmark-warmup N     Warm-up rounds per engine (HD §7 FR-08 standard: 100).
  --benchmark-rounds N     Measured rounds per engine (HD §7 FR-08 standard: 1000).
  --order-mode MODE        Benchmark engine order: 'rotated' (default) or 'sequential'.
  --export-evidence        Export run artifacts into an isolated directory under reports/runs/.
  --clean-volumes          Reset volumes before startup and remove volumes on teardown (NFR-03 rehearsal).
  --keep-up                Keep containers running after evaluation (default: always auto-down on exit).
  -h, --help               Show this help message and exit.

Examples:
  bash scripts/evaluate.sh --host-only
  bash scripts/evaluate.sh --quick-benchmark
  bash scripts/evaluate.sh --export-evidence
  bash scripts/evaluate.sh --clean-volumes --include-moodle --export-evidence
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
    --host-only)
        HOST_ONLY=1; shift
        ;;
    --include-moodle)
        INCLUDE_MOODLE=1; shift
        ;;
    --skip-moodle)
        INCLUDE_MOODLE=0; shift
        ;;
    --quick-benchmark)
        BENCHMARK_WARMUP=20
        BENCHMARK_ROUNDS=100; shift
        ;;
    --skip-benchmark)
        SKIP_BENCHMARK=1; shift
        ;;
    --benchmark-warmup)
        [[ $# -ge 2 && "$2" =~ ^[0-9]+$ ]] || {
            echo "Invalid value for --benchmark-warmup" >&2; exit 2
        }
        BENCHMARK_WARMUP="$2"; shift 2
        ;;
    --benchmark-rounds)
        [[ $# -ge 2 && "$2" =~ ^[1-9][0-9]*$ ]] || {
            echo "Invalid value for --benchmark-rounds" >&2; exit 2
        }
        BENCHMARK_ROUNDS="$2"; shift 2
        ;;
    --order-mode)
        [[ $# -ge 2 && ("$2" == "rotated" || "$2" == "sequential") ]] || {
            echo "Invalid --order-mode" >&2; exit 2
        }
        BENCHMARK_ORDER="$2"; shift 2
        ;;
    --export-evidence)
        EXPORT_EVIDENCE=1; shift
        ;;
    --clean-volumes)
        CLEAN_VOLUMES=1; shift
        ;;
    --keep-up)
        KEEP_UP=1; shift
        ;;
    -h | --help)
        usage; exit 0
        ;;
    *)
        echo "Unknown option: $1" >&2
        usage >&2; exit 2
        ;;
    esac
done

log_banner() {
    printf '\n========================================================================\n'
    printf '[EVAL] %s\n' "$1"
    printf '========================================================================\n'
}

record_stage() {
    STAGE_NAMES+=("$1")
    STAGE_RESULTS+=("$2")
    STAGE_DURATIONS+=("$3")
}

run_stage() {
    local name="$1"
    shift
    log_banner "$name"
    local t0 t1 elapsed
    t0="$(date +%s)"
    if "$@"; then
        t1="$(date +%s)"
        elapsed="$((t1 - t0))"
        record_stage "$name" "PASS" "${elapsed}s"
        return 0
    else
        local rc=$?
        t1="$(date +%s)"
        elapsed="$((t1 - t0))"
        record_stage "$name" "FAIL (rc=$rc)" "${elapsed}s"
        return "$rc"
    fi
}

teardown_stacks() {
    if [[ "$KEEP_UP" -eq 1 ]]; then
        log_banner "Teardown skipped (--keep-up)"
        return 0
    fi

    if [[ "$MOODLE_STARTED" -eq 1 ]]; then
        log_banner "Teardown: Moodle LMS lab (down)"
        if [[ "$CLEAN_VOLUMES" -eq 1 ]]; then
            bash infrastructure/moodle/manage.sh purge --volumes || true
        else
            bash infrastructure/moodle/manage.sh down || true
        fi
        MOODLE_STARTED=0
    fi

    if [[ "$AUTHZ_STARTED" -eq 1 ]]; then
        log_banner "Teardown: Authorization Platform (down)"
        if [[ "$CLEAN_VOLUMES" -eq 1 ]]; then
            docker compose down --volumes --remove-orphans || true
        else
            docker compose down --remove-orphans || true
        fi
        AUTHZ_STARTED=0
    fi
}

format_checklist_markdown() {
    local final_rc="$1"
    local total_elapsed="$2"
    cat <<EOF
# SRS §4.1 & HD §11 Evaluation Run Summary

- **Exit Code:** \`$final_rc\` · **Wall Time:** \`${total_elapsed}s\`
- **Mode:** \`$([[ "$HOST_ONLY" -eq 1 ]] && echo 'host-only' || echo 'live-docker')\` · \`clean_volumes=$CLEAN_VOLUMES\` · \`include_moodle=$INCLUDE_MOODLE\`
- **Benchmark Config:** \`$([[ "$SKIP_BENCHMARK" -eq 1 ]] && echo 'skipped' || echo "warmup=$BENCHMARK_WARMUP, rounds=$BENCHMARK_ROUNDS, order=$BENCHMARK_ORDER")\`

| Code | Acceptance Criterion (SRS §4.1 / HD §11) | Status |
| :--- | :--- | :--- |
| \`SRS 4.1-1\` | Cases FR-01 through FR-05 match across all three engines (FR-06). | **${S_41_1}** |
| \`SRS 4.1-2\` | Structured audit log recorded for every API call (FR-07 / DR-04). | **${S_41_2}** |
| \`SRS 4.1-3\` | Fair p95 latency across all three engines on identical iterations (FR-08, 100/1000 rounds). | **${S_41_3}** |
| \`SRS 4.1-4\` | README rebuilds the lab cleanly on a fresh machine (NFR-03). | **${S_41_4}** |
| \`General 1\` | README rebuilds on a clean machine with pinned tool versions. | **${S_GEN_1}** |
| \`General 2\` | Traceability matrix covers all FR/NFR (plus IF/DR). | **${S_GEN_2}** |
| \`General 3\` | Zero secrets, real user data, or production URLs in repo (NFR-01, NFR-02, NFR-04). | **${S_GEN_3}** |
EOF
}

print_summary() {
    local final_rc="$1"
    local end_epoch total_elapsed
    end_epoch="$(date +%s)"
    total_elapsed="$((end_epoch - START_EPOCH))"

    printf '\n========================================================================\n'
    printf 'EXECUTION STAGES (Total time: %ss | Exit code: %s)\n' "$total_elapsed" "$final_rc"
    printf '========================================================================\n'
    printf '%-50s | %-14s | %s\n' "Stage" "Result" "Duration"
    printf '%-50s-+-%-14s-+-%s\n' \
        "--------------------------------------------------" "--------------" "--------"
    local i
    for i in "${!STAGE_NAMES[@]}"; do
        printf '%-50s | %-14s | %s\n' "${STAGE_NAMES[$i]}" "${STAGE_RESULTS[$i]}" "${STAGE_DURATIONS[$i]}"
    done

    printf '\n========================================================================\n'
    printf 'SRS §4.1 & HD §11 ACCEPTANCE CHECKLIST SUMMARY\n'
    printf '========================================================================\n'
    printf '  SRS 4.1-1  FR-01..FR-05 match across 3 engines (FR-06) : %s\n' "$S_41_1"
    printf '  SRS 4.1-2  Audit log for every API call (FR-07/DR-04)  : %s\n' "$S_41_2"
    printf '  SRS 4.1-3  p95 latency on 100/1000 rounds (FR-08)      : %s\n' "$S_41_3"
    printf '  SRS 4.1-4  Clean rebuild via README (NFR-03)           : %s\n' "$S_41_4"
    printf '  General 1  Clean rebuild + pinned tool versions        : %s\n' "$S_GEN_1"
    printf '  General 2  Traceability matrix (21/21 FR/NFR/IF/DR)    : %s\n' "$S_GEN_2"
    printf '  General 3  No secrets/PII/prod URLs (NFR-01/02/04)     : %s\n' "$S_GEN_3"
    printf '========================================================================\n'

    if [[ "$EXPORT_EVIDENCE" -eq 1 && -n "${AUTHZ_RUN_DIR:-}" && -d "${AUTHZ_RUN_DIR}" ]]; then
        format_checklist_markdown "$final_rc" "$total_elapsed" >"$AUTHZ_RUN_DIR/acceptance_summary.md"
        printf 'Exported run summary: %s\n' "$AUTHZ_RUN_DIR/acceptance_summary.md"
    fi
}

cleanup() {
    local rc=$?
    trap - EXIT INT TERM
    set +e
    teardown_stacks
    print_summary "$rc"
    exit "$rc"
}

trap cleanup EXIT INT TERM

if [[ "$EXPORT_EVIDENCE" -eq 1 && -z "${AUTHZ_RUN_DIR:-}" ]]; then
    AUTHZ_RUN_DIR="$(python3 -c 'from scripts.verification.support import create_run_directory; print(create_run_directory())')"
    export AUTHZ_RUN_DIR
    printf '[EVAL] Isolated output directory: %s\n' "$AUTHZ_RUN_DIR"
fi

# ------------------------------------------------------------------------------
# Stage 1: Host-side Compose, Policy, Traceability, and Hardening Tests
# ------------------------------------------------------------------------------
if run_stage "1. Host-side Compose, Policy & Layout Tests" bash scripts/run-tests.sh; then
    S_GEN_2="PASS"
    S_GEN_3="PASS (static review; live NFR-04 pending)"
else
    S_GEN_2="FAIL"
    S_GEN_3="FAIL"
    exit 1
fi

# ------------------------------------------------------------------------------
# Stage 2: Sample Data & 5-File Starter ZIP Verification
# ------------------------------------------------------------------------------
SAMPLE_STATIC_ARGS=()
if [[ "$EXPORT_EVIDENCE" -eq 1 && "$HOST_ONLY" -eq 1 ]]; then
    SAMPLE_STATIC_ARGS+=(--export-evidence)
fi
if ! run_stage "2. Sample Data & Starter ZIP Verification" \
    python3 scripts/verification/evaluate_sample_data.py "${SAMPLE_STATIC_ARGS[@]}"; then
    S_GEN_3="FAIL"
    exit 1
fi

if [[ "$HOST_ONLY" -eq 1 ]]; then
    record_stage "3-10. Live Docker Runtime Stages" "PENDING (--host-only)" "0s"
    exit 0
fi

# ------------------------------------------------------------------------------
# Pre-flight: Verify Docker daemon access before launching containers
# ------------------------------------------------------------------------------
if ! docker info >/dev/null 2>&1; then
    echo "ERROR: Cannot connect to the Docker daemon." >&2
    echo "Start Docker (e.g. 'sudo systemctl start docker') or grant access to /var/run/docker.sock." >&2
    echo "Tip: Run 'bash scripts/evaluate.sh --host-only' for offline checks without Docker." >&2
    record_stage "Docker Daemon Pre-flight" "FAIL" "0s"
    exit 1
fi

# ------------------------------------------------------------------------------
# Stage 3 & 4: Containerized Policy Unit Checks (OPA Rego + Cedar --check)
# ------------------------------------------------------------------------------
run_stage "3. OPA Rego Unit Tests (authz_test.rego)" \
    docker run --rm \
    -v "$REPO_ROOT/policies/opa:/policies:ro" \
    -v "$REPO_ROOT/data/sample/data.json:/data/data.json:ro" \
    openpolicyagent/opa:1.9.0-static test /policies /data/data.json -v

run_stage "4. Cedar Strict Schema & Entity Check" \
    docker compose \
    --env-file infrastructure/cedar-service/.env.example \
    -f infrastructure/cedar-service/docker-compose.yml \
    run --rm --no-deps --build cedar --check

# ------------------------------------------------------------------------------
# Stage 5: Start Authorization Platform (UP)
# ------------------------------------------------------------------------------
start_authz_platform() {
    python3 infrastructure/keycloak/scripts/render_realm.py prepare
    if [[ "$CLEAN_VOLUMES" -eq 1 ]]; then
        docker compose down --volumes --remove-orphans || true
    fi
    AUTHZ_STARTED=1
    docker compose up -d --build --wait
}
run_stage "5. Start Authorization Platform (UP)" start_authz_platform

# ------------------------------------------------------------------------------
# Stage 6: Direct Native 3-Engine Check (IF-02, IF-03, IF-04)
# ------------------------------------------------------------------------------
run_stage "6. Native 3-Engine Check (15 shared cases)" \
    python3 scripts/verification/verify_engines.py keycloak opa cedar --wait

# ------------------------------------------------------------------------------
# Stage 7: Unified Decision API Conformance + FR-07 Audit + NFR-04 Safety
# ------------------------------------------------------------------------------
CONFORMANCE_ARGS=(--wait)
if [[ "$EXPORT_EVIDENCE" -eq 1 ]]; then
    CONFORMANCE_ARGS+=(--export-evidence)
fi
if run_stage "7. Decision API FR-01..FR-07 + NFR-04 Check" \
    python3 scripts/verification/verify_conformance.py "${CONFORMANCE_ARGS[@]}"; then
    S_41_1="PASS"
    S_41_2="PASS"
    S_GEN_3="PASS"
else
    S_41_1="FAIL"
    S_41_2="FAIL"
    S_GEN_3="FAIL"
    exit 1
fi

# ------------------------------------------------------------------------------
# Stage 8: Live Cross-Engine Comparison on 15 Shared Cases
# ------------------------------------------------------------------------------
SAMPLE_LIVE_ARGS=(--live-api)
if [[ "$EXPORT_EVIDENCE" -eq 1 ]]; then
    SAMPLE_LIVE_ARGS+=(--export-evidence)
fi
run_stage "8. Live 15-Case Cross-Engine Comparison" \
    python3 scripts/verification/evaluate_sample_data.py "${SAMPLE_LIVE_ARGS[@]}"

# ------------------------------------------------------------------------------
# Stage 9: Decision API ASGI Endpoint Tests
# ------------------------------------------------------------------------------
run_stage "9. Decision API ASGI Endpoint Tests" \
    docker compose run --rm --no-deps \
    -v "$REPO_ROOT/tests:/tests:ro" \
    -v "$REPO_ROOT/scripts:/scripts:ro" \
    -v "$REPO_ROOT/data:/data:ro" \
    decision-api python -m unittest /tests/test_decision_api.py -v

# ------------------------------------------------------------------------------
# Stage 10: Fair Latency Benchmark (FR-08 & HD §12)
# ------------------------------------------------------------------------------
if [[ "$SKIP_BENCHMARK" -eq 0 ]]; then
    BENCH_ARGS=(
        --wait
        --warmup-rounds "$BENCHMARK_WARMUP"
        --rounds "$BENCHMARK_ROUNDS"
        --order-mode "$BENCHMARK_ORDER"
    )
    if [[ "$EXPORT_EVIDENCE" -eq 1 ]]; then
        BENCH_ARGS+=(--export-evidence)
    fi
    if run_stage "10. Latency Benchmark (FR-08)" \
        python3 scripts/verification/benchmark_engines.py "${BENCH_ARGS[@]}"; then
        if [[ "$BENCHMARK_WARMUP" -ge 100 && "$BENCHMARK_ROUNDS" -ge 1000 ]]; then
            S_41_3="PASS"
        else
            S_41_3="PENDING (quick run ${BENCHMARK_WARMUP}/${BENCHMARK_ROUNDS} < HD §7 100/1000)"
        fi
    else
        S_41_3="FAIL"
        exit 1
    fi
else
    record_stage "10. Latency Benchmark (FR-08)" "SKIP" "0s"
    S_41_3="PENDING (--skip-benchmark)"
fi

if [[ "$CLEAN_VOLUMES" -eq 1 ]]; then
    S_41_4="PASS (clean-volume rehearsal on this host)"
    S_GEN_1="PASS (clean-volume rehearsal on this host)"
else
    S_41_4="PENDING (re-run with --clean-volumes on fresh host)"
    S_GEN_1="PENDING (re-run with --clean-volumes on fresh host)"
fi

# ------------------------------------------------------------------------------
# Stage 11 (Optional): Standalone Moodle LMS Lab
# ------------------------------------------------------------------------------
if [[ "$INCLUDE_MOODLE" -eq 1 ]]; then
    start_and_verify_moodle() {
        [[ -f infrastructure/moodle/.env ]] || bash infrastructure/moodle/manage.sh configure
        if [[ "$CLEAN_VOLUMES" -eq 1 ]]; then
            bash infrastructure/moodle/manage.sh purge --volumes || true
        fi
        MOODLE_STARTED=1
        bash infrastructure/moodle/manage.sh demo
    }
    run_stage "11. Moodle LMS Lab Up + Seed + Smoke Test" start_and_verify_moodle
else
    record_stage "11. Moodle LMS Lab" "SKIP" "0s"
fi

# Automatic teardown runs via `trap cleanup EXIT` right here.
