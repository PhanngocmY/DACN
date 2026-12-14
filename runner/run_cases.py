import argparse
import os
import sys
import httpx
import yaml
from tabulate import tabulate


def load_cases(cases_path: str, include_extended: bool = False):
    if not os.path.exists(cases_path):
        raise FileNotFoundError(f"Không tìm thấy file ca kiểm thử tại: {cases_path}")
    with open(cases_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    cases = list(data.get("cases", []))
    if include_extended:
        cases.extend(data.get("extended_cases", []))
    return cases


def main():
    parser = argparse.ArgumentParser(description="Chạy bộ ca kiểm thử phân quyền so sánh các engine (FR-06)")
    parser.add_argument("--api-url", default=os.getenv("API_URL", "http://localhost:8000"), help="URL của Decision API")
    parser.add_argument("--cases-file", default=os.getenv("CASES_FILE", "/app/data/cases.yaml"), help="Đường dẫn file cases.yaml")
    parser.add_argument("--engines", default="opa,cedar,keycloak", help="Danh sách engine cần chạy")
    parser.add_argument("--include-extended", action="store_true", help="Chạy thêm 8 ca extended_cases")
    parser.add_argument("--out-evidence", default="/app/evidence/ket_qua_kiem_thu.md", help="File xuất kết quả nghiệm thu")
    args = parser.parse_args()

    if not os.path.exists(args.cases_file) and os.path.exists("data/cases.yaml"):
        args.cases_file = "data/cases.yaml"

    cases = load_cases(args.cases_file, include_extended=args.include_extended)
    engines = [e.strip() for e in args.engines.split(",") if e.strip()]

    print("\n=======================================================")
    print(f"🚀 BẮT ĐẦU CHẠY KIỂM THỬ PHÂN QUYỀN ({len(cases)} CA)")
    print(f"📡 API Gateway: {args.api_url}")
    print(f"⚙️  Engines: {', '.join(engines)}")
    print(f"📄 Tập ca: {args.cases_file}")
    print("=======================================================\n")

    # > KEYCLOAK_TIMEOUT (45s) để nhận rõ err_503 từ API thay vì ngắt kết nối sớm.
    client = httpx.Client(timeout=50.0)
    try:
        resp = client.get(f"{args.api_url}/health")
        if resp.status_code != 200:
            print(f"⚠️ API Gateway /health trả về: {resp.status_code}")
    except Exception as e:
        print(f"❌ Không thể kết nối tới API tại {args.api_url}: {e}")
        sys.exit(1)

    table_data = []
    headers = ["CaID", "Yêu cầu", "Subject", "Action", "Resource", "Kỳ vọng"] + [e.upper() for e in engines] + ["Trạng thái"]

    total_matched = 0
    engine_stats = {e: {"allow": 0, "deny": 0, "error": 0, "match": 0} for e in engines}

    for c in cases:
        case_id = c["id"]
        yeu_cau = c.get("yeu_cau", "")
        subject = c["subject"]
        action = c["action"]
        res = c["resource"]
        res_display = f"{res.get('type')}:{res.get('id')}"
        expected = c["expected"]

        row = [case_id, yeu_cau, subject, action, res_display, expected]
        case_matched = True

        for e in engines:
            payload = {
                "subject": subject,
                "action": action,
                "resource": {"type": res.get("type"), "id": res.get("id")},
                "engine": e,
            }
            try:
                r = client.post(f"{args.api_url}/authorize", json=payload)
                dec = r.json().get("decision", "error") if r.status_code == 200 else f"err_{r.status_code}"
            except Exception:
                dec = "conn_err"

            row.append(dec)
            if dec == "allow":
                engine_stats[e]["allow"] += 1
            elif dec == "deny":
                engine_stats[e]["deny"] += 1
            else:
                engine_stats[e]["error"] += 1

            if dec == expected:
                engine_stats[e]["match"] += 1
            else:
                case_matched = False

        if case_matched:
            total_matched += 1
        row.append("✅ KHỚP" if case_matched else "❌ LỆCH")
        table_data.append(row)

    rendered_table = tabulate(table_data, headers=headers, tablefmt="grid")
    print(rendered_table)

    print("\n---------------- TỔNG HỢP KẾT QUẢ ----------------")
    for e in engines:
        st = engine_stats[e]
        err_note = f" | Lỗi = {st['error']}" if st["error"] else ""
        print(f"🔹 {e.upper()}: Allow = {st['allow']} | Deny = {st['deny']}{err_note} | Khớp kỳ vọng = {st['match']}/{len(cases)}")
    print(f"🎯 Tổng số ca khớp toàn diện cả {len(engines)} engine: {total_matched}/{len(cases)}")
    print("---------------------------------------------------\n")

    for out_path in (args.out_evidence, "/app/evidence/FR-06/ket_qua_run_cases.md"):
        try:
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(f"# Báo Cáo Kết Quả Kiểm Thử {len(cases)} Ca Dùng Chung\n\n")
                f.write(f"- Ngày chạy: `{os.popen('date').read().strip()}`\n")
                f.write(f"- Tổng số ca khớp toàn diện: **{total_matched}/{len(cases)}**\n\n")
                f.write("```\n" + rendered_table + "\n```\n\n")
                f.write("## Thống Kê Từng Engine\n\n")
                for e in engines:
                    st = engine_stats[e]
                    err_note = f", Lỗi: {st['error']}" if st["error"] else ""
                    f.write(f"- **{e.upper()}**: Allow: {st['allow']}, Deny: {st['deny']}{err_note}, Khớp kỳ vọng: {st['match']}/{len(cases)}\n")
            print(f"💾 Đã lưu kết quả nghiệm thu vào: {out_path}")
        except Exception as e:
            print(f"⚠️ Không thể ghi file {out_path}: {e}")

    if total_matched != len(cases):
        sys.exit(1)


if __name__ == "__main__":
    main()
