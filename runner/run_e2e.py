import argparse
import os
import sys
from typing import Dict, Optional

import httpx
import yaml
from tabulate import tabulate


def load_yaml(cases_path: str):
    if not os.path.exists(cases_path):
        raise FileNotFoundError(f"Không tìm thấy file ca kiểm thử tại: {cases_path}")
    with open(cases_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_jwt_for_user(
    client: httpx.Client,
    keycloak_url: str,
    realm: str,
    client_id: str,
    username: str,
    password: str,
    cache: Dict[str, Optional[str]],
) -> Optional[str]:
    if username == "khach_la":
        return None
    if username in cache:
        return cache[username]

    token_url = f"{keycloak_url.rstrip('/')}/realms/{realm}/protocol/openid-connect/token"
    resp = client.post(
        token_url,
        data={
            "grant_type": "password",
            "client_id": client_id,
            "username": username,
            "password": password,
        },
    )
    if resp.status_code == 200:
        tok = resp.json().get("access_token")
        cache[username] = tok
        return tok
    cache[username] = None
    return None


def main():
    parser = argparse.ArgumentParser(description="Bộ chạy kiểm thử đầu-cuối (E2E) đăng nhập JWT thật qua lớp ứng dụng")
    parser.add_argument("--api-url", default=os.getenv("API_URL", "http://localhost:8000"))
    parser.add_argument("--keycloak-url", default=os.getenv("KEYCLOAK_INTERNAL_URL", "http://keycloak:8080"))
    parser.add_argument("--realm", default=os.getenv("KEYCLOAK_REALM", "k6-lab"))
    parser.add_argument("--fe-client-id", default=os.getenv("KEYCLOAK_FE_CLIENT_ID", "k6-demo-app"))
    parser.add_argument("--password", default=os.getenv("LAB_DEMO_PASSWORD", "Lab@2026!"))
    parser.add_argument("--cases-file", default=os.getenv("CASES_FILE", "/app/data/cases.yaml"))
    parser.add_argument("--engines", default="opa,cedar,keycloak")
    parser.add_argument("--out-evidence", default="/app/evidence/FR-06/ket_qua_e2e.md")
    args = parser.parse_args()

    if not os.path.exists(args.cases_file) and os.path.exists("data/cases.yaml"):
        args.cases_file = "data/cases.yaml"

    data = load_yaml(args.cases_file)
    all_cases = list(data.get("cases", [])) + list(data.get("extended_cases", []))
    auth_error_cases = list(data.get("auth_error_cases", []))
    engines = [e.strip() for e in args.engines.split(",") if e.strip()]

    client = httpx.Client(timeout=10.0)
    token_cache: Dict[str, Optional[str]] = {}

    print("\n=======================================================")
    print(f"🌐 CHẠY KIỂM THỬ ĐẦU-CUỐI E2E ({len(all_cases)} CA + {len(auth_error_cases)} CA 401)")
    print(f"📡 BE API: {args.api_url} | Keycloak: {args.keycloak_url}")
    print(f"⚙️  Engines: {', '.join(engines)}")
    print("=======================================================\n")

    table_rows = []
    headers = ["CaID", "Subject", "HTTP Request", "Kỳ vọng HTTP"] + [e.upper() for e in engines] + ["Trạng thái"]
    total_matched = 0

    for c in all_cases:
        cid = c["id"]
        subject = c["subject"]
        action = c["action"]
        rtype = c["resource"]["type"]
        rid = c["resource"]["id"]
        expected_http = c["expected_http"]

        prefix = "syllabi" if rtype == "syllabus" else "courses"
        method = "GET" if action == "view" else "PUT"
        path = f"/api/{prefix}/{rid}"

        token = get_jwt_for_user(
            client, args.keycloak_url, args.realm, args.fe_client_id, subject, args.password, token_cache
        )

        row = [cid, subject, f"{method} {path}", expected_http]
        matched = True

        for e in engines:
            req_headers = {"X-Auth-Engine": e}
            if token:
                req_headers["Authorization"] = f"Bearer {token}"

            try:
                if method == "GET":
                    resp = client.get(f"{args.api_url}{path}", headers=req_headers)
                else:
                    resp = client.put(
                        f"{args.api_url}{path}",
                        headers=req_headers,
                        json={"noi_dung": f"Nội dung kiểm thử E2E ({cid})"},
                    )
                code = resp.status_code
            except Exception:
                code = 0

            row.append(code)
            if code != expected_http:
                matched = False

        if matched:
            total_matched += 1
        row.append("✅ KHỚP" if matched else "❌ LỆCH")
        table_rows.append(row)

    rendered_main = tabulate(table_rows, headers=headers, tablefmt="grid")
    print(rendered_main)

    # Nhóm ca 401 riêng (không đưa vào bảng so khớp 3 engine)
    auth_rows = []
    auth_matched = 0
    for ac in auth_error_cases:
        req_headers = {}
        if ac["mode"] == "invalid_token":
            req_headers["Authorization"] = "Bearer invalid.jwt.token"
        if ac["method"] == "GET":
            r = client.get(f"{args.api_url}{ac['path']}", headers=req_headers)
        else:
            r = client.put(f"{args.api_url}{ac['path']}", headers=req_headers, json={"noi_dung": "test"})
        ok = r.status_code == ac["expected_http"]
        if ok:
            auth_matched += 1
        auth_rows.append([ac["id"], ac["mode"], f"{ac['method']} {ac['path']}", ac["expected_http"], r.status_code, "✅ KHỚP" if ok else "❌ LỆCH"])

    rendered_auth = tabulate(
        auth_rows,
        headers=["CaID", "Tình huống", "HTTP Request", "Kỳ vọng HTTP", "Thực tế HTTP", "Trạng thái"],
        tablefmt="grid",
    )
    print("\n--- Nhóm Ca Kiểm Thử Xác Thực (401) ---")
    print(rendered_auth)

    print(f"\n🎯 E2E Phân quyền: {total_matched}/{len(all_cases)} ca khớp | Xác thực 401: {auth_matched}/{len(auth_error_cases)} ca khớp\n")

    try:
        os.makedirs(os.path.dirname(args.out_evidence), exist_ok=True)
        with open(args.out_evidence, "w", encoding="utf-8") as f:
            f.write("# Báo Cáo Kiểm Thử Đầu-Cuối (E2E với JWT thật)\n\n")
            f.write(f"- Ngày chạy: `{os.popen('date').read().strip()}`\n")
            f.write(f"- Ca phân quyền: **{total_matched}/{len(all_cases)}** khớp\n")
            f.write(f"- Ca xác thực 401: **{auth_matched}/{len(auth_error_cases)}** khớp\n\n")
            f.write("## Bảng Ca Phân Quyền (200 / 403 / 401)\n\n```\n" + rendered_main + "\n```\n\n")
            f.write("## Nhóm Ca Kiểm Thử Token (401)\n\n```\n" + rendered_auth + "\n```\n")
        print(f"💾 Đã lưu báo cáo E2E vào: {args.out_evidence}")
    except Exception as e:
        print(f"⚠️ Không thể ghi file {args.out_evidence}: {e}")

    if total_matched != len(all_cases) or auth_matched != len(auth_error_cases):
        sys.exit(1)


if __name__ == "__main__":
    main()
