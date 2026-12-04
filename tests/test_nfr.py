import json
import os
import re
import yaml

from api.engine_cedar import EngineCedar
from api.reason_helper import ReasonHelper

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _load_data_json():
    with open(os.path.join(ROOT_DIR, "data", "data.json"), "r", encoding="utf-8") as f:
        return json.load(f)


def _load_cases_yaml():
    with open(os.path.join(ROOT_DIR, "data", "cases.yaml"), "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _facts_from_seed(data: dict, subject: str, rtype: str, rid: str) -> dict:
    user = data["users"].get(subject)
    user_fact = None
    if user:
        user_fact = {
            "username": subject,
            "ho_ten": user.get("ho_ten", subject),
            "role": user["role"],
            "khoa": user["khoa"],
            "khoa_phu": user.get("khoa_phu", []),
        }
    res_fact = None
    if rtype == "syllabus" and rid in data["syllabi"]:
        s = data["syllabi"][rid]
        res_fact = {"id": rid, "khoa": s["khoa"], "ten": s["ten"], "noi_dung": s.get("noi_dung", "")}
    elif rtype == "course" and rid in data["courses"]:
        c = data["courses"][rid]
        res_fact = {
            "id": rid,
            "ten": c.get("ten", rid),
            "noi_dung": c.get("noi_dung", ""),
            "instructors": c.get("instructors", []),
            "enrolled": c.get("enrolled", []),
            "cancelled": c.get("cancelled", []),
        }
    return {"user": user_fact, "resource": res_fact}


def test_nfr04_deny_reasons_do_not_leak_other_users():
    """
    NFR-04: Lý do từ chối không được chứa username hay dữ liệu người dùng khác.
    """
    data = _load_data_json()
    cases_doc = _load_cases_yaml()
    all_cases = cases_doc["cases"] + cases_doc.get("extended_cases", [])
    usernames = list(data["users"].keys())
    helper = ReasonHelper()

    for c in all_cases:
        if c["expected"] != "deny":
            continue
        facts = _facts_from_seed(data, c["subject"], c["resource"]["type"], c["resource"]["id"])
        reason = helper.evaluate_reason(
            subject=c["subject"],
            action=c["action"],
            resource_type=c["resource"]["type"],
            resource_id=c["resource"]["id"],
            decision="deny",
            facts=facts,
        )
        assert reason and len(reason.strip()) > 5
        for other_user in usernames:
            assert other_user not in reason, f"NFR-04 violation in {c['id']}: leaked {other_user} in '{reason}'"


def test_nfr02_cases_yaml_structure():
    """
    NFR-02: Kiểm tra 15 ca cốt lõi (5 allow, 10 deny) + trường expected_http.
    """
    cases_doc = _load_cases_yaml()
    core = cases_doc["cases"]
    assert len(core) == 15
    assert sum(1 for c in core if c["expected"] == "allow") == 5
    assert sum(1 for c in core if c["expected"] == "deny") == 10
    for c in core:
        assert c["expected_http"] in (200, 401, 403)


def test_nfr01_no_real_school_urls_or_moodle_accounts():
    """
    NFR-01 & Mục 9: Không chứa URL Keycloak/Moodle thật của trường hay tài khoản thật trong mã nguồn.
    """
    forbidden_patterns = [
        r"stu\.edu\.vn",
        r"DH52\d{6}",
    ]
    scan_dirs = ["api", "fe/src", "policies", "db", "runner", "scripts"]
    for rel_dir in scan_dirs:
        full_dir = os.path.join(ROOT_DIR, rel_dir)
        if not os.path.exists(full_dir):
            continue
        for root, _, files in os.walk(full_dir):
            for fname in files:
                fpath = os.path.join(root, fname)
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                for pat in forbidden_patterns:
                    assert not re.search(pat, content), f"Found forbidden pattern {pat} in {fpath}"


def test_cedar_dynamic_entities_builder():
    """
    Kiểm tra EngineCedar.build_entities sinh JSON hợp lệ từ facts.
    """
    data = _load_data_json()
    facts = _facts_from_seed(data, "sv_01", "course", "LMS-ATTT01")
    entities_json = EngineCedar.build_entities("sv_01", "course", "LMS-ATTT01", facts)
    entities = json.loads(entities_json)
    uids = {(e["uid"]["type"], e["uid"]["id"]) for e in entities}
    assert ("User", "sv_01") in uids
    assert ("User", "gv_cntt_01") in uids
    assert ("Course", "LMS-ATTT01") in uids
