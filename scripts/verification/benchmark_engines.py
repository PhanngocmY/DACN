"""Fair latency benchmark (SRS FR-08 & HD §12) across Keycloak, OPA, and Cedar via IF-01.

Methodology grounded in SRS-TTTN-K6 §3.2 FR-08, §4.1 and HD-TTTN-K6 §7 FR-08, §12:
- Reads exclusively from the single shared data/sample/cases.yaml (15 cases, NFR-02).
- Acceptance workload (HD §7 FR-08): 100 warm-up rounds (1,500 req/engine) + 1,000 measured rounds
  (15,000 req/engine, 45,000 total) over the exact same HTTP keep-alive path (POST /v1/authorize)
  with audit logging enabled. Smaller runs are explicitly marked non-acceptance.
- Primary apples-to-apples metric: caller-side end-to-end HTTP latency (`client_ms`).
- Mandatory stratification to prevent LM09 tail distortion:
    1. Full 15 canonical cases (all subjects)
    2. 14 known-subject cases (steady-state policy evaluation without LM09 auth rejection)
    3. Unknown-subject boundary case LM09 + count of LM09 inside the slowest 5% tail
- Rotates engine execution order across rounds by default to eliminate sequential/thermal bias.
- Reports `api_latency_ms` and `engine_latency_ms` strictly as diagnostic metrics with explicit
  clock-scope disclosure (HD §12).
- Never silently drops errors; any HTTP error or decision mismatch increments `errors` and exits 1.

Uses Python standard library only.
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import gzip
import json
import math
import http.client
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
API_ROOT = REPO_ROOT / "src" / "decision-api"
for path in (str(REPO_ROOT), str(API_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from app.audit import summarize_latencies
from scripts.verification.support import (
    DEFAULT_API_URL,
    ENGINES,
    KeepAliveClient,
    export_directory,
    load_cases,
    load_sample_data,
)
from scripts.verification.verify_conformance import wait_for_api


def collect_machine_specs() -> dict[str, str]:
    cpu = platform.processor() or "unknown"
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.lower().startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass

    ram = "unknown"
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("MemTotal:"):
                kb = int(line.split()[1])
                ram = f"{kb / (1024 * 1024):.1f} GiB"
                break
    except (OSError, ValueError):
        pass

    docker_version = "unavailable"
    try:
        docker_version = subprocess.check_output(
            ["docker", "--version"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:  # noqa: BLE001
        pass

    git_head = "unknown"
    try:
        git_head = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:  # noqa: BLE001
        pass

    return {
        "os": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "cpu": cpu,
        "cpu_cores": str(os.cpu_count() or "unknown"),
        "ram": ram,
        "python": platform.python_version(),
        "docker": docker_version,
        "git_head": git_head,
    }


def _rotated_engines(round_index: int) -> tuple[str, ...]:
    shift = (round_index - 1) % len(ENGINES)
    return ENGINES[shift:] + ENGINES[:shift]


def export_benchmark_evidence(
    *,
    output_dir: Path,
    run_timestamp: str,
    api_url: str,
    warmup_rounds: int,
    rounds: int,
    order_mode: str,
    cases_count: int,
    unknown_case_ids: list[str],
    specs: dict[str, str],
    auth_mode: str,
    summary: dict[str, dict[str, Any]],
    raw_rows: list[tuple[str, int, str, str, float, float, float, int]],
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    fr08_compliant = (auth_mode == "lab_subject" and cases_count == 15 and warmup_rounds >= 100
                      and rounds >= 1000 and not any(row["errors"] for row in summary.values()))

    # 1. Compressed raw CSV for full independent recalculation
    raw_path = output_dir / "raw_latencies.csv.gz"
    with gzip.open(raw_path, "wt", encoding="utf-8", newline="") as gz:
        writer = csv.writer(gz)
        writer.writerow(
            [
                "engine",
                "round",
                "case_id",
                "decision",
                "client_ms",
                "api_latency_ms",
                "engine_latency_ms",
                "http_status",
            ]
        )
        writer.writerows(raw_rows)

    # 2. Machine-readable summary JSON
    summary_payload = {
        "timestamp": run_timestamp,
        "api_url": api_url,
        "order_mode": order_mode,
        "fr08_acceptance_compliant": fr08_compliant,
        "warmup_rounds": warmup_rounds,
        "warmup_requests_per_engine": warmup_rounds * cases_count,
        "measurement_rounds": rounds,
        "measurement_requests_per_engine": rounds * cases_count,
        "cases_per_round": cases_count,
        "unknown_subject_case_ids": unknown_case_ids,
        "audit_logging_enabled": True,
        "primary_metric": "client_ms",
        "auth_mode": auth_mode,
        "concurrency": 1,
        "keycloak_token_cache": ("Pre-issued PKCE access tokens, introspected per request" if auth_mode == "bearer_jwt"
                                 else "short-lived in-memory OIDC token cache for known subjects"),
        "clock_scope_disclosure": {
            "client_ms": "End-to-end HTTP caller round-trip through POST /v1/authorize (identical scope across all 3 engines).",
            "api_latency_ms": "Decision API adapter call wrapper (excludes subject resolution and audit write).",
            "engine_latency_ms": (
                "DIAGNOSTIC ONLY (HD §12): Cedar measures in-process Rust is_authorized(); "
                "OPA measures HTTP round-trip to /v1/data; Keycloak measures HTTP UMA round-trip "
                "or /token rejection on unknown subject LM09."
            ),
        },
        "machine_specs": specs,
        "engines": summary,
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # 3. Markdown report grounded in SRS FR-08 & HD §12
    compliance_label = "PASS (meets HD §7 FR-08: warm-up >= 100, rounds >= 1000)" if fr08_compliant else (
        "Supplemental authenticated comparison, outside FR-08" if auth_mode == "bearer_jwt"
        else "Not accepted. Check workload and error counts"
    )
    lines = [
        "# Authorization Latency Benchmark Report: P50 / P95 / P99 (FR-08)",
        "",
        f"- **Measurement timestamp (UTC):** `{run_timestamp}`",
        f"- **HD §7 FR-08 Workload Status:** `{compliance_label}`",
        f"- **Shared target endpoint (`IF-01`):** `POST {api_url}/v1/authorize` (HTTP keep-alive, JSONL audit logging enabled)",
        f"- **Shared test suite (`NFR-02`):** `data/sample/cases.yaml` (`{cases_count}` cases; unknown-subject boundary: `{', '.join(unknown_case_ids)}`)",
        f"- **Execution ordering:** `{order_mode}`",
        f"- **Warm-up:** `{warmup_rounds}` rounds × `{cases_count}` cases = `{warmup_rounds * cases_count}` requests/engine *(excluded from results)*",
        f"- **Measured workload:** `{rounds}` rounds × `{cases_count}` cases = `{rounds * cases_count}` requests/engine *(total `{rounds * cases_count * len(ENGINES)}` requests)*",
        "- **Primary apples-to-apples metric (`HD §12`):** Caller-side end-to-end HTTP latency (`client_ms`).",
        "- **Raw benchmark data:** [raw_latencies.csv.gz](./raw_latencies.csv.gz) · [summary.json](./summary.json)",
        "",
        "## Benchmark Host Environment",
        "",
        f"- **Operating System:** `{specs['os']}`",
        f"- **CPU:** `{specs['cpu']}` (`{specs['cpu_cores']}` threads)",
        f"- **RAM:** `{specs['ram']}`",
        f"- **Python / Docker / Git:** `Python {specs['python']}` · `{specs['docker']}` · `HEAD {specs['git_head']}`",
        "",
        "## 1. Primary Fair Comparison: End-to-End Caller Latency (`client_ms`)",
        "",
        f"### 1a. {cases_count} cases ({auth_mode})",
        "",
        "| Engine | Samples | Errors | Min (ms) | Mean (ms) | P50 (ms) | P90 (ms) | P95 (ms) | P99 (ms) | Max (ms) | Serial calls/s |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for engine in ENGINES:
        s = summary[engine]
        c = s["client_latency"]
        lines.append(
            f"| `{engine}` | {s['samples']} | {s['errors']} | {c['min_ms']:.3f} | {c['mean_ms']:.3f} "
            f"| {c['p50_ms']:.3f} | {c['p90_ms']:.3f} | **{c['p95_ms']:.3f}** | {c['p99_ms']:.3f} "
            f"| {c['max_ms']:.3f} | {s['throughput_rps']:.1f} |"
        )

    if auth_mode == "bearer_jwt":
        lines.append("\nIncludes token introspection. Excludes login, Moodle page rendering and LM09.")
    else:
        lines.extend(
            [
                "",
                "### 1b. Stratified Breakdown (Known Subjects vs. Unknown-Subject Boundary `LM09`)",
                "",
                "> Because `LM09` (`khach_la`) is `1/15 = 6.67%` of requests, any authentication-rejection cost above `p95` (slowest `5%`) dominates the combined 15-case `p95`. Always read both columns together.",
                "",
                "| Engine | 15-Case P95 (ms) | 14 Known-Subject P50 (ms) | 14 Known-Subject P95 (ms) | LM09 P95 (ms) | LM09 in Slowest 5% Tail |",
                "| :--- | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for engine in ENGINES:
            s = summary[engine]
            all_c = s["client_latency"]
            known_c = s["stratified_client_latency"]["known_subjects"]
            unk_c = s["stratified_client_latency"]["unknown_subjects"]
            tail = s["stratified_client_latency"]["unknown_in_slowest_5pct"]
            tail_size = s["stratified_client_latency"]["slowest_5pct_size"]
            lines.append(
                f"| `{engine}` | {all_c['p95_ms']:.3f} | {known_c['p50_ms']:.3f} | **{known_c['p95_ms']:.3f}** "
                f"| {unk_c['p95_ms']:.3f} | {tail}/{tail_size} |"
            )

    lines.extend(
        [
            "",
            "## 2. Diagnostic Breakdown Only (Non-Comparable Clocks — HD §12)",
            "",
            "> **Do NOT divide `engine_latency_ms` across engines to claim speedup ratios:** Cedar measures in-process Rust `is_authorized()`, whereas OPA and Keycloak measure HTTP round-trips (and Keycloak `LM09` measures `/token` rejection before UMA).",
            "",
            "| Engine | API Adapter P50 (ms) | API Adapter P95 (ms) | Engine Diagnostic P50 (ms) | Engine Diagnostic P95 (ms) |",
            "| :--- | ---: | ---: | ---: | ---: |",
        ]
    )
    for engine in ENGINES:
        s = summary[engine]
        api_l = s["api_latency"]
        eng_l = s["engine_latency"]
        lines.append(
            f"| `{engine}` | {api_l['p50_ms']:.3f} | {api_l['p95_ms']:.3f} | {eng_l['p50_ms']:.3f} | {eng_l['p95_ms']:.3f} |"
        )

    (output_dir / "benchmark_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--api-url",
        default=DEFAULT_API_URL,
        help="Base URL of Decision API (default: http://127.0.0.1:8000)",
    )
    parser.add_argument(
        "--warmup-rounds",
        type=int,
        default=100,
        help="Warm-up rounds of all 15 cases per engine (HD §7 FR-08 standard: 100)",
    )
    parser.add_argument(
        "--rounds",
        type=int,
        default=1000,
        help="Measurement rounds of all 15 cases per engine (HD §7 FR-08 standard: 1000)",
    )
    parser.add_argument(
        "--order-mode",
        choices=("rotated", "sequential"),
        default="rotated",
        help="Engine execution order across rounds: 'rotated' (default, fairer) or 'sequential'",
    )
    parser.add_argument(
        "--wait",
        action="store_true",
        help="Wait for Decision API and all 3 engines to report healthy",
    )
    parser.add_argument(
        "--export-evidence",
        action="store_true",
        help="Export report, summary.json, and raw_latencies.csv.gz to reports/runs/<run>/FR-08/",
    )
    parser.add_argument("--moodle-sso", action="store_true",
                        help="Use lab PKCE tokens and the fixed loopback SSO API. Exclude unknown users.")
    args = parser.parse_args()
    if args.moodle_sso:
        from scripts.verification.verify_moodle_sso import API, benchmark_tokens
        args.api_url = API

    if args.warmup_rounds < 0 or args.rounds <= 0:
        parser.error("--warmup-rounds must be >= 0 and --rounds must be > 0")

    cases = load_cases()
    sample_users = set(load_sample_data().get("users", {}).keys())
    unknown_case_ids = [c["id"] for c in cases if c["subject"] not in sample_users]

    tokens = {}
    auth_mode = "bearer_jwt" if args.moodle_sso else "lab_subject"
    if args.moodle_sso:
        cases = [case for case in cases if case["subject"] in sample_users]
    specs = collect_machine_specs()
    client = KeepAliveClient(args.api_url, timeout=15.0)
    run_timestamp = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    try:
        if args.wait:
            wait_for_api(client)

        summary = {}
        raw_rows = []
        total_errors = 0
        if args.moodle_sso:
            tokens = benchmark_tokens({case["subject"] for case in cases})
        elapsed = dict.fromkeys(ENGINES, 0.0)
        print(f"{auth_mode}: {len(cases)} cases, {args.warmup_rounds} warm-up + {args.rounds} measured rounds")
        for r_idx in range(1 - args.warmup_rounds, args.rounds + 1):
            order = _rotated_engines(r_idx) if args.order_mode == "rotated" else ENGINES
            for case in cases:
                subject = case["subject"]
                for engine in order:
                    headers = {}
                    payload = dict(engine=engine, action=case["action"], resource=case["resource"])
                    if args.moodle_sso:
                        headers["Authorization"] = "Bearer " + tokens[subject]
                    else:
                        payload["subject"] = subject
                    start = time.perf_counter()
                    try:
                        status, body, client_ms = client.request_json(
                            "POST", "/v1/authorize", payload=payload, headers=headers
                        )
                    except (OSError, http.client.HTTPException):
                        status, body, client_ms = 0, {}, (time.perf_counter() - start) * 1000
                    duration = time.perf_counter() - start
                    valid = (
                        status == 200 and isinstance(body, dict)
                        and body.get("decision") == case["expected"]
                        and body.get("allow") is (case["expected"] == "allow")
                        and body.get("auth_mode") == auth_mode and body.get("subject") == subject
                        and all(body.get(key) == payload[key] for key in ("engine", "action", "resource"))
                        and all(type(body.get(key)) in (int, float) and math.isfinite(body[key]) and body[key] >= 0
                                for key in ("latency_ms", "engine_latency_ms"))
                    )
                    if r_idx <= 0:
                        if not valid:
                            raise RuntimeError(f"Warm-up failed: {engine} {case['id']} HTTP {status}")
                        continue
                    elapsed[engine] += duration
                    raw_rows.append((engine, r_idx, case["id"], body["decision"] if valid else "error",
                                     round(client_ms, 3), body["latency_ms"] if valid else 0.0,
                                     body["engine_latency_ms"] if valid else 0.0, status))

        known = {case["id"] for case in cases if case["subject"] in sample_users}
        for engine in ENGINES:
            valid_rows = [row for row in raw_rows if row[0] == engine and row[3] != "error"]
            errors = args.rounds * len(cases) - len(valid_rows)
            total_errors += errors
            tail = sorted(valid_rows, key=lambda row: -row[4])[:math.ceil(len(valid_rows) * 0.05)]
            summary[engine] = {
                "samples": len(valid_rows),
                "errors": errors,
                "wall_seconds": round(elapsed[engine], 3),
                "throughput_rps": round(len(valid_rows) / max(elapsed[engine], 1e-6), 2),
                "api_latency": summarize_latencies([row[5] for row in valid_rows]),
                "engine_latency": summarize_latencies([row[6] for row in valid_rows]),
                "client_latency": summarize_latencies([row[4] for row in valid_rows]),
                "stratified_client_latency": {
                    "known_subjects": summarize_latencies([row[4] for row in valid_rows if row[2] in known]),
                    "unknown_subjects": (summarize_latencies([row[4] for row in valid_rows if row[2] not in known])
                                         if not args.moodle_sso else None),
                    "slowest_5pct_size": len(tail),
                    "unknown_in_slowest_5pct": sum(row[2] not in known for row in tail),
                },
            }
            stats = summary[engine]["client_latency"]
            print(f"[{engine}] samples={len(valid_rows)}, errors={errors}, "
                  f"client p50={stats['p50_ms']}ms p95={stats['p95_ms']}ms p99={stats['p99_ms']}ms")

        if args.export_evidence:
            output_dir = export_directory() / ("SSO" if args.moodle_sso else "FR-08")
            export_benchmark_evidence(
                output_dir=output_dir,
                run_timestamp=run_timestamp,
                api_url=args.api_url,
                warmup_rounds=args.warmup_rounds,
                rounds=args.rounds,
                order_mode=args.order_mode,
                cases_count=len(cases),
                unknown_case_ids=[] if args.moodle_sso else unknown_case_ids,
                specs=specs,
                auth_mode=auth_mode,
                summary=summary,
                raw_rows=raw_rows,
            )
            print(f"Exported benchmark evidence under {output_dir}")

        return 1 if total_errors > 0 else 0
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
