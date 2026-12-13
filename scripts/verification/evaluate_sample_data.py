"""Sample-data and starter-bundle verification grounded strictly in SRS-TTTN-K6, HD-TTTN-K6, and the starter ZIP.

Verifies using Python standard library only:
1. Starter ZIP integrity: byte-exact SHA-256 check for all 5 extracted files
   (`data/sample/data.json`, `data/sample/cases.yaml`, `data/examples/cedar-entities.json`,
    `data/examples/cedar-policies.cedar`, `data/examples/keycloak-realm.json`).
2. `NFR-02`: Single shared `data/sample/cases.yaml` across the entire repository.
3. `DR-01`..`DR-03`: Minimum logical entity attributes, synthetic-only accounts, and disjoint course rosters.
4. `FR-01`..`FR-05`: Canonical 15-case schema and boundary case coverage (`CT06`, `LM03`, `LM04`, `LM09`).
5. Cross-artifact consistency: `data/examples/cedar-entities.json`, `infrastructure/keycloak/config/realm-template.json`,
   `policies/opa/authz.rego`, `policies/cedar/policies.cedar`, and `data/moodle/catalog.json`.
6. Optional `--live-api`: deterministic `15/15` agreement (`FR-06`) across Keycloak, OPA, and Cedar
   via `POST /v1/authorize/compare`.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from typing import Any
import zipfile

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.verification.support import (
    CASES_PATH,
    DATA_JSON_PATH,
    DEFAULT_API_URL,
    ENGINES,
    KeepAliveClient,
    export_directory,
    extract_requirement_id,
    load_cases,
    load_sample_data,
)

VALID_ROLES = {"giang_vien", "sinh_vien"}
VALID_ACTIONS = {"view", "edit"}
VALID_RESOURCE_TYPES = {"syllabus", "course"}
VALID_EXPECTED = {"allow", "deny"}
REQUIRED_FR_CODES = ("FR-01", "FR-02", "FR-03", "FR-04", "FR-05")

ORIGINALS_DIR = REPO_ROOT / "docs" / "specifications" / "originals"
STARTER_ZIP_MAPPING: tuple[tuple[str, str], ...] = (
    ("N06_K6_Phan_quyen/data.json", "data/sample/data.json"),
    ("N06_K6_Phan_quyen/cases.yaml", "data/sample/cases.yaml"),
    ("N06_K6_Phan_quyen/cedar_entities.json", "data/examples/cedar-entities.json"),
    ("N06_K6_Phan_quyen/policies_mau.cedar", "data/examples/cedar-policies.cedar"),
    ("N06_K6_Phan_quyen/realm-k6-lab.json", "data/examples/keycloak-realm.json"),
)

CEDAR_EXAMPLE_ENTITIES_PATH = REPO_ROOT / "data" / "examples" / "cedar-entities.json"
KEYCLOAK_REALM_TEMPLATE_PATH = REPO_ROOT / "infrastructure/keycloak/config/realm-template.json"
OPA_POLICY_PATH = REPO_ROOT / "policies" / "opa" / "authz.rego"
CEDAR_POLICY_PATH = REPO_ROOT / "policies" / "cedar" / "policies.cedar"
MOODLE_CATALOG_PATH = REPO_ROOT / "data/moodle/catalog.json"


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _check_starter_zip_bundle() -> tuple[str, str, dict[str, str]]:
    """Verify all 5 files extracted from the starter ZIP archive match byte-for-byte."""
    hashes: dict[str, str] = {}
    missing_local: list[str] = []
    for _, local_rel in STARTER_ZIP_MAPPING:
        local_path = REPO_ROOT / local_rel
        if local_path.is_file():
            hashes[local_rel] = _sha256_bytes(local_path.read_bytes())
        else:
            missing_local.append(local_rel)

    if missing_local:
        return "FAIL", f"Missing extracted starter files: {missing_local}", hashes

    zips = sorted(ORIGINALS_DIR.glob("*.zip")) if ORIGINALS_DIR.is_dir() else []
    if not zips:
        return (
            "PENDING",
            "Private starter ZIP not present locally (gitignored); all 5 extracted files exist with SHA-256 recorded.",
            hashes,
        )

    zip_path = zips[0]
    mismatches: list[str] = []
    with zipfile.ZipFile(zip_path) as archive:
        for zip_entry, local_rel in STARTER_ZIP_MAPPING:
            if zip_entry not in archive.namelist():
                mismatches.append(f"{zip_entry} missing inside {zip_path.name}")
                continue
            zip_hash = _sha256_bytes(archive.read(zip_entry))
            if zip_hash != hashes[local_rel]:
                mismatches.append(f"{local_rel} differs from {zip_path.name}:{zip_entry}")

    if mismatches:
        return "FAIL", "; ".join(mismatches), hashes
    return "PASS", f"All 5 extracted files match {zip_path.name} byte-for-byte", hashes


def _check_cedar_entities_alignment(sample_data: dict[str, Any]) -> tuple[str, str]:
    """Check that starter cedar-entities.json mirrors data.json entities and excludes unenrolled students."""
    if not CEDAR_EXAMPLE_ENTITIES_PATH.is_file():
        return "FAIL", "Missing data/examples/cedar-entities.json"
    entities = json.loads(CEDAR_EXAMPLE_ENTITIES_PATH.read_text(encoding="utf-8"))
    by_uid = {(e["uid"]["type"], e["uid"]["id"]): e["attrs"] for e in entities}

    issues: list[str] = []
    for uid, u in sample_data.get("users", {}).items():
        attrs = by_uid.get(("User", uid))
        if attrs is None:
            issues.append(f"Missing User::{uid}")
        elif attrs.get("role") != u.get("role") or attrs.get("khoa") != u.get("khoa"):
            issues.append(f"User::{uid} attrs mismatch")
    for sid, s in sample_data.get("syllabi", {}).items():
        attrs = by_uid.get(("Syllabus", sid))
        if attrs is None or attrs.get("khoa") != s.get("khoa"):
            issues.append(f"Syllabus::{sid} mismatch")
    for cid, c in sample_data.get("courses", {}).items():
        attrs = by_uid.get(("Course", cid))
        if attrs is None:
            issues.append(f"Missing Course::{cid}")
            continue
        inst_ids = {item["__entity"]["id"] for item in attrs.get("instructors", [])}
        enr_ids = {item["__entity"]["id"] for item in attrs.get("enrolled", [])}
        if inst_ids != set(c.get("instructors", [])):
            issues.append(f"Course::{cid} instructors mismatch")
        if enr_ids != set(c.get("enrolled", [])):
            issues.append(f"Course::{cid} enrolled mismatch")
        if enr_ids & set(c.get("unenrolled", [])):
            issues.append(f"Course::{cid} includes unenrolled student in enrolled")

    if issues:
        return "FAIL", "; ".join(issues)
    return "PASS", f"{len(entities)} Cedar entities align with data/sample/data.json (unenrolled students excluded)"


def evaluate_static_sample_data() -> dict[str, Any]:
    """Verify starter ZIP extraction, DR-01..DR-03, NFR-02, FR-01..FR-05 cases, and policy alignment."""
    checks: list[dict[str, str]] = []
    failures: list[str] = []

    def record(req: str, name: str, status: str, detail: str) -> None:
        checks.append({"requirement": req, "check": name, "status": status, "detail": detail})
        if status == "FAIL":
            failures.append(f"[{req}] {name}: {detail}")

    # 1. All 5 starter ZIP files match byte-for-byte
    zip_status, zip_detail, file_hashes = _check_starter_zip_bundle()
    record("Starter ZIP", "5-File Starter Archive Provenance (SHA-256)", zip_status, zip_detail)

    # 2. Single canonical cases.yaml (SRS §3.4 NFR-02)
    skip_parts = {".git", ".venv", "target", "node_modules", "__pycache__"}
    found_cases_files = [
        str(p.relative_to(REPO_ROOT))
        for p in sorted(REPO_ROOT.rglob("cases.yaml"))
        if not any(part in skip_parts for part in p.parts)
    ]
    record(
        "NFR-02",
        "Single Shared Case Table (cases.yaml)",
        "PASS" if found_cases_files == ["data/sample/cases.yaml"] else "FAIL",
        f"found={found_cases_files}",
    )

    sample_data = load_sample_data(DATA_JSON_PATH)
    cases = load_cases(CASES_PATH)
    users: dict[str, Any] = sample_data.get("users", {})
    syllabi: dict[str, Any] = sample_data.get("syllabi", {})
    courses: dict[str, Any] = sample_data.get("courses", {})

    # 3. DR-01, DR-02, DR-03 minimum attributes & synthetic-only constraints (SRS §3.3)
    dr_issues: list[str] = []
    for uid, u in users.items():
        if not isinstance(u, dict):
            dr_issues.append(f"DR-01 user {uid} is not an object")
            continue
        if u.get("role") not in VALID_ROLES:
            dr_issues.append(f"DR-01 user {uid} invalid role {u.get('role')!r}")
        if not u.get("khoa"):
            dr_issues.append(f"DR-01 user {uid} missing primary faculty 'khoa'")
    faculties = {s.get("khoa") for s in syllabi.values() if isinstance(s, dict) and s.get("khoa")}
    if len(faculties) < 2:
        dr_issues.append(f"DR-02 requires at least 2 distinct faculties, found {sorted(faculties)}")
    for sid, s in syllabi.items():
        if not isinstance(s, dict) or not s.get("khoa") or not s.get("ten"):
            dr_issues.append(f"DR-02 syllabus {sid} missing 'khoa' or 'ten'")
    for cid, c in courses.items():
        if not isinstance(c, dict):
            dr_issues.append(f"DR-03 course {cid} is not an object")
            continue
        for key in ("instructors", "enrolled", "unenrolled"):
            if not isinstance(c.get(key), list):
                dr_issues.append(f"DR-03 course {cid} missing list field {key!r}")
    record(
        "DR-01..DR-03",
        "Minimum Logical Entity Attributes",
        "PASS" if not dr_issues and users and syllabi and courses else "FAIL",
        (
            f"{len(users)} synthetic users, {len(syllabi)} syllabi ({sorted(faculties)}), {len(courses)} courses"
            if not dr_issues
            else "; ".join(dr_issues)
        ),
    )

    # 4. Referential & roster disjointness consistency
    ref_issues: list[str] = []
    for cid, course in courses.items():
        instructors = set(course.get("instructors", []))
        enrolled = set(course.get("enrolled", []))
        unenrolled = set(course.get("unenrolled", []))
        if enrolled & unenrolled:
            ref_issues.append(f"{cid}: overlapping enrolled & unenrolled {sorted(enrolled & unenrolled)}")
        if instructors & (enrolled | unenrolled):
            ref_issues.append(f"{cid}: overlapping instructors & students")
        for uid in instructors:
            if uid not in users or users[uid].get("role") != "giang_vien":
                ref_issues.append(f"{cid}: instructor {uid} invalid or not giang_vien")
            elif cid not in users[uid].get("courses_teach", []):
                ref_issues.append(f"{cid}: instructor {uid} missing {cid} in courses_teach")
        for uid in enrolled | unenrolled:
            if uid not in users or users[uid].get("role") != "sinh_vien":
                ref_issues.append(f"{cid}: student {uid} invalid or not sinh_vien")
    for uid, u in users.items():
        for cid in u.get("courses_teach", []):
            if cid not in courses or uid not in courses[cid].get("instructors", []):
                ref_issues.append(f"user {uid} courses_teach={cid} not mirrored in courses.{cid}.instructors")
    record(
        "DR-01..DR-03",
        "Referential & Roster Disjointness Consistency",
        "PASS" if not ref_issues else "FAIL",
        "Disjoint enrolled/unenrolled sets and symmetric instructor mappings verified"
        if not ref_issues
        else "; ".join(ref_issues),
    )

    # 5. Canonical 15-case table schema & FR-01..FR-05 coverage (HD §6, §7)
    case_ids = [c["id"] for c in cases]
    dup_ids = [cid for cid, count in Counter(case_ids).items() if count > 1]
    case_issues: list[str] = []
    for case in cases:
        if case["action"] not in VALID_ACTIONS:
            case_issues.append(f"{case['id']}: invalid action {case['action']!r}")
        if case["resource"]["type"] not in VALID_RESOURCE_TYPES:
            case_issues.append(f"{case['id']}: invalid resource type {case['resource']['type']!r}")
        if case["expected"] not in VALID_EXPECTED:
            case_issues.append(f"{case['id']}: invalid expected {case['expected']!r}")

    by_fr = Counter(extract_requirement_id(c) for c in cases)
    by_expected = Counter(c["expected"] for c in cases)
    missing_fr = [fr for fr in REQUIRED_FR_CODES if by_fr.get(fr, 0) == 0]
    unknown_subject_cases = [c["id"] for c in cases if c["subject"] not in users]
    boundaries = {
        "CT06": any(c["id"] == "CT06" for c in cases),
        "LM03": any(c["id"] == "LM03" for c in cases),
        "LM04": any(c["id"] == "LM04" for c in cases),
        "LM09": bool(unknown_subject_cases),
    }
    missing_boundaries = [k for k, ok in boundaries.items() if not ok]
    record(
        "FR-01..FR-05",
        "Canonical 15-Case Table & Requirement Coverage",
        "PASS" if not dup_ids and not case_issues and not missing_fr and not missing_boundaries else "FAIL",
        (
            f"{len(cases)} unique cases ({by_expected.get('allow', 0)} allow / {by_expected.get('deny', 0)} deny); "
            f"FR groups={dict(sorted(by_fr.items()))}; boundaries={list(boundaries.keys())}"
            if not dup_ids and not case_issues and not missing_fr and not missing_boundaries
            else f"dup={dup_ids}, issues={case_issues}, missing_fr={missing_fr}, missing_boundaries={missing_boundaries}"
        ),
    )

    # 6. Starter Cedar entities alignment with data.json
    ce_status, ce_detail = _check_cedar_entities_alignment(sample_data)
    record("IF-04 / ZIP", "Starter Cedar Entities Alignment", ce_status, ce_detail)

    # 7. Deployment policy artifacts alignment (Keycloak, OPA, Cedar)
    kc_status = "FAIL"
    kc_detail = "infrastructure/keycloak/config/realm-template.json not found"
    if KEYCLOAK_REALM_TEMPLATE_PATH.is_file():
        realm = json.loads(KEYCLOAK_REALM_TEMPLATE_PATH.read_text(encoding="utf-8"))
        kc_users = {u["username"] for u in realm.get("users", [])}
        if kc_users == set(users.keys()):
            kc_status = "PASS"
            kc_detail = f"Keycloak realm template declares all {len(kc_users)} sample users"
        else:
            kc_detail = f"Keycloak users {sorted(kc_users)} != sample users {sorted(users.keys())}"
    record("IF-02", "Keycloak Realm Template Alignment", kc_status, kc_detail)

    pol_ok = OPA_POLICY_PATH.is_file() and CEDAR_POLICY_PATH.is_file()
    record(
        "IF-03 / IF-04",
        "OPA & Cedar Deployment Policy Presence",
        "PASS" if pol_ok else "FAIL",
        "policies/opa/authz.rego and policies/cedar/policies.cedar present"
        if pol_ok
        else "Missing OPA or Cedar deployment policy file",
    )

    # 8. Moodle reads users and enrolments from the shared file. Check the course metadata.
    catalog = json.loads(MOODLE_CATALOG_PATH.read_text(encoding="utf-8")) if MOODLE_CATALOG_PATH.is_file() else {}
    aligned = bool(courses) and set(catalog.get("courses", {})) == set(courses)
    record("DR-03 (Moodle)", "Moodle Course Catalog", "PASS" if aligned else "FAIL",
           "Moodle catalog covers all sample courses" if aligned else "Missing or mismatched data/moodle/catalog.json")

    users_covered = sorted({c["subject"] for c in cases if c["subject"] in users})
    syllabi_covered = sorted({c["resource"]["id"] for c in cases if c["resource"]["type"] == "syllabus"})
    courses_covered = sorted({c["resource"]["id"] for c in cases if c["resource"]["type"] == "course"})

    return {
        "status": "FAIL" if failures else "PASS",
        "failures": failures,
        "checks": checks,
        "provenance_sha256": file_hashes,
        "srs_notes": [
            "CT06 (gv_kiem_2khoa): expected=deny under primary-faculty rule per starter cases.yaml (lecturer confirmation requested in cases.yaml, see SRS §4.3).",
            "DB_CTDT curriculum.syllabus (SRS §1.4 / HD §6): lab data is synthetic and isolated from production university systems (NFR-01).",
        ],
        "dataset_summary": {
            "users_total": len(users),
            "lecturers": sum(1 for u in users.values() if u.get("role") == "giang_vien"),
            "students": sum(1 for u in users.values() if u.get("role") == "sinh_vien"),
            "syllabi_total": len(syllabi),
            "courses_total": len(courses),
            "cases_total": len(cases),
            "expected_allow": by_expected.get("allow", 0),
            "expected_deny": by_expected.get("deny", 0),
            "by_requirement": dict(sorted(by_fr.items())),
            "entity_coverage": {
                "users_covered": f"{len(users_covered)}/{len(users)}",
                "syllabi_covered": f"{len(syllabi_covered)}/{len(syllabi)}",
                "courses_covered": f"{len(courses_covered)}/{len(courses)}",
                "unknown_subject_cases": unknown_subject_cases,
            },
        },
    }


def evaluate_live_conformance(api_url: str, timeout: float = 15.0) -> dict[str, Any]:
    """Run deterministic 15/15 cross-engine comparison (`FR-06`) via POST /v1/authorize/compare."""
    cases = load_cases(CASES_PATH)
    client = KeepAliveClient(api_url, timeout=timeout)
    per_engine = {eng: {"matched": 0, "mismatched": 0, "errors": 0} for eng in ENGINES}
    rows: list[dict[str, Any]] = []
    consistent_count = 0
    failures: list[str] = []

    try:
        for case in cases:
            payload = {
                "subject": case["subject"],
                "action": case["action"],
                "resource": case["resource"],
            }
            status, body, client_ms = client.request_json("POST", "/v1/authorize/compare", payload=payload)
            if status != 200 or not isinstance(body, dict) or "results" not in body:
                failures.append(f"{case['id']}: /v1/authorize/compare HTTP {status} {body}")
                for eng in ENGINES:
                    per_engine[eng]["errors"] += 1
                continue

            expected = case["expected"]
            consistent = body.get("consistent") is True
            if consistent:
                consistent_count += 1
            else:
                failures.append(f"{case['id']}: engines disagreed or returned error")

            decisions: dict[str, str] = {}
            for eng in ENGINES:
                res = body["results"].get(eng, {})
                dec = str(res.get("decision", "error"))
                decisions[eng] = dec
                if res.get("status") != "ok" or dec not in ("allow", "deny"):
                    per_engine[eng]["errors"] += 1
                    failures.append(f"{case['id']}/{eng}: engine_error status={res.get('status')} decision={dec}")
                elif dec == expected:
                    per_engine[eng]["matched"] += 1
                else:
                    per_engine[eng]["mismatched"] += 1
                    failures.append(f"{case['id']}/{eng}: expected {expected}, got {dec}")

            rows.append(
                {
                    "id": case["id"],
                    "expected": expected,
                    "decisions": decisions,
                    "consistent": consistent,
                    "compare_client_ms": round(client_ms, 3),
                }
            )
    finally:
        client.close()

    return {
        "api_url": api_url,
        "status": "FAIL" if failures else "PASS",
        "cases_total": len(cases),
        "consistent_cases": consistent_count,
        "engines": per_engine,
        "failures": failures,
        "rows": rows,
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    static = report["static_evaluation"]
    ds = static["dataset_summary"]
    live = report.get("live_evaluation")

    lines = [
        "# Sample Data & Starter Bundle Verification Report (SRS-TTTN-K6)",
        "",
        f"- **Generated (UTC):** `{report['timestamp']}`",
        f"- **Static Dataset Check:** `{static['status']}`",
        f"- **Live 3-Engine Conformance (`FR-06`):** `{live['status'] if live else 'PENDING (run with --live-api)'}`",
        f"- **Canonical Files:** `data/sample/data.json` (`sha256:{static['provenance_sha256']['data/sample/data.json'][:16]}...`), "
        f"`data/sample/cases.yaml` (`sha256:{static['provenance_sha256']['data/sample/cases.yaml'][:16]}...`)",
        "",
        "## 1. Canonical Sample Dataset Summary (`DR-01`..`DR-03`, `NFR-02`)",
        "",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| Synthetic Users (`DR-01`) | `{ds['users_total']}` (`{ds['lecturers']}` lecturers / `{ds['students']}` students) |",
        f"| Synthetic Resources (`DR-02`, `DR-03`) | `{ds['syllabi_total']}` syllabi / `{ds['courses_total']}` courses |",
        f"| Shared Test Cases (`NFR-02`) | `{ds['cases_total']}` (`{ds['expected_allow']}` allow / `{ds['expected_deny']}` deny) |",
        f"| Requirement Distribution | `{ds['by_requirement']}` |",
        f"| Entity Coverage | Users `{ds['entity_coverage']['users_covered']}`, Syllabi `{ds['entity_coverage']['syllabi_covered']}`, Courses `{ds['entity_coverage']['courses_covered']}` |",
        "",
        "## 2. Verification Checks (SRS / HD / Starter ZIP)",
        "",
        "| Ref | Check | Status | Detail |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for item in static["checks"]:
        lines.append(f"| `{item['requirement']}` | {item['check']} | **{item['status']}** | {item['detail']} |")

    lines.extend(["", "## 3. SRS & Starter Bundle Notes", ""])
    for note in static["srs_notes"]:
        lines.append(f"- {note}")

    if live is not None:
        lines.extend(
            [
                "",
                "## 4. Live Cross-Engine Conformance (`FR-06` — 15 Shared Cases)",
                "",
                f"- **Decision API:** `{live['api_url']}/v1/authorize/compare`",
                f"- **Consistent Cases:** `{live['consistent_cases']}/{live['cases_total']}`",
                "",
                "| Engine | Matched | Mismatched | Engine Errors | Status |",
                "| :--- | ---: | ---: | ---: | :--- |",
            ]
        )
        for eng in ENGINES:
            st = live["engines"][eng]
            ok = st["matched"] == live["cases_total"] and st["mismatched"] == 0 and st["errors"] == 0
            lines.append(f"| `{eng}` | {st['matched']}/{live['cases_total']} | {st['mismatched']} | {st['errors']} | **{'PASS' if ok else 'FAIL'}** |")

    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--live-api",
        action="store_true",
        help="Also verify 15/15 cross-engine agreement via Decision API POST /v1/authorize/compare",
    )
    parser.add_argument(
        "--api-url",
        default=DEFAULT_API_URL,
        help=f"Decision API base URL for --live-api (default: {DEFAULT_API_URL})",
    )
    parser.add_argument("--output-md", type=Path, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=Path, help="Optional path to write JSON report")
    parser.add_argument(
        "--export-evidence",
        action="store_true",
        help="Write sample-data/evaluation.{md,json} into the isolated run directory under reports/runs/",
    )
    args = parser.parse_args()

    static_eval = evaluate_static_sample_data()
    live_eval = evaluate_live_conformance(args.api_url) if args.live_api else None

    overall_failed = (static_eval["status"] == "FAIL") or (
        live_eval is not None and live_eval["status"] == "FAIL"
    )
    report: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "status": "FAIL" if overall_failed else "PASS",
        "static_evaluation": static_eval,
        "live_evaluation": live_eval,
    }

    md = render_markdown_report(report)
    print(md, end="")

    output_md = args.output_md
    output_json = args.output_json
    if args.export_evidence:
        run_dir = export_directory()
        output_md = output_md or (run_dir / "sample-data" / "evaluation.md")
        output_json = output_json or (run_dir / "sample-data" / "evaluation.json")

    if output_md:
        output_md.parent.mkdir(parents=True, exist_ok=True)
        output_md.write_text(md, encoding="utf-8")
    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if overall_failed:
        print("SAMPLE DATA VERIFICATION FAILED:", file=sys.stderr)
        for err in static_eval["failures"]:
            print(f"  - [static] {err}", file=sys.stderr)
        if live_eval:
            for err in live_eval["failures"]:
                print(f"  - [live] {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
