import argparse
import json
import os
import sys
from typing import Optional

import httpx
import numpy as np
import yaml
from tabulate import tabulate

# Cho phép import api.db khi chạy trực tiếp từ runner/benchmark.py
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
try:
    from api import db as api_db
except Exception:
    api_db = None


def load_cases(cases_path: str):
    if not os.path.exists(cases_path):
        raise FileNotFoundError(f"Không tìm thấy file ca kiểm thử tại: {cases_path}")
    with open(cases_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data.get("cases", [])


def prepare_benchmark_cases(cases):
    """Loại các ca không gọi engine (như khach_la / LM09) khỏi vòng đo của cả 3 engine."""
    valid = [c for c in cases if c.get("subject") != "khach_la"]
    excluded = [c for c in cases if c.get("subject") == "khach_la"]
    return valid, excluded


def extract_valid_sample(status_code: int, body: Optional[dict]):
    """Chỉ nhận mẫu HTTP 200 hợp lệ có decision != 'error' và latency_ms > 0."""
    if status_code != 200 or not isinstance(body, dict):
        return "error", None, None
    if body.get("decision") == "error":
        return "error", None, None
    lat_a = body.get("latency_ms")
    if lat_a is None or float(lat_a) <= 0.0:
        return "zero", None, None
    lat_b = body.get("end_to_end_ms")
    lat_b_val = float(lat_b) if lat_b is not None and float(lat_b) > 0.0 else None
    return "ok", float(lat_a), lat_b_val


def get_machine_specs():
    try:
        cpu_info = os.popen("lscpu | grep 'Model name' | sed 's/Model name:[ \t]*//'").read().strip()
    except Exception:
        cpu_info = "Unknown CPU"
    try:
        mem_info = os.popen("free -h | grep 'Mem:' | awk '{print $2}'").read().strip()
    except Exception:
        mem_info = "Unknown RAM"
    return cpu_info or "Linux Host", mem_info or ">= 8GB"


def save_benchmark_to_db(row: dict) -> None:
    if api_db is None:
        return
    try:
        api_db.execute(
            """
            INSERT INTO benchmark_run (
                engine, n, warmup, p50, p90, p95,
                p50_e2e, p90_e2e, p95_e2e,
                mean_ms, min_ms, max_ms, config_json
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
            """,
            (
                row["engine"],
                row["n"],
                row["warmup"],
                row["p50"],
                row["p90"],
                row["p95"],
                row["p50_e2e"],
                row["p90_e2e"],
                row["p95_e2e"],
                row["mean_ms"],
                row["min_ms"],
                row["max_ms"],
                json.dumps(row["config_json"], ensure_ascii=False),
            ),
        )
    except Exception as e:
        print(f"⚠️ Không thể lưu benchmark vào PostgreSQL: {e}")


def main():
    parser = argparse.ArgumentParser(description="Script đo độ trễ p95 chuẩn hóa cho OPA, Cedar và Keycloak (Mốc A và B)")
    parser.add_argument("--api-url", default=os.getenv("API_URL", "http://localhost:8000"), help="URL API Gateway")
    parser.add_argument("--cases-file", default=os.getenv("CASES_FILE", "/app/data/cases.yaml"), help="File ca kiểm thử")
    parser.add_argument("--engines", default="opa,cedar,keycloak", help="Danh sách engines")
    parser.add_argument("--warmup", type=int, default=100, help="Số lần warm-up")
    parser.add_argument("--iterations", type=int, default=1000, help="Số lần lặp đo chính thức mỗi engine")
    parser.add_argument("--out-evidence", default="/app/evidence/ket_qua_do_do_tre_p95.md", help="File xuất kết quả")
    args = parser.parse_args()

    if not os.path.exists(args.cases_file) and os.path.exists("data/cases.yaml"):
        args.cases_file = "data/cases.yaml"

    all_cases = load_cases(args.cases_file)
    cases, excluded_cases = prepare_benchmark_cases(all_cases)
    if not cases:
        raise RuntimeError("Không còn ca hợp lệ để đo benchmark sau khi lọc khach_la.")
    excluded_ids = ", ".join(c.get("id", "?") for c in excluded_cases) or "không có"
    engines = [e.strip() for e in args.engines.split(",") if e.strip()]
    cpu_spec, mem_spec = get_machine_specs()

    print("\n=======================================================")
    print("⏱️  CHƯƠNG TRÌNH ĐO HIỆU NĂNG & ĐỘ TRỄ P95 (FR-08)")
    print(f"💻 Cấu hình thử nghiệm: CPU: {cpu_spec} | RAM: {mem_spec}")
    print(f"🔥 Warm-up: {args.warmup} requests")
    print(f"🔁 Số lần lặp (N): {args.iterations} requests / engine")
    print(f"🧹 Ca loại khỏi vòng đo (khach_la): {len(excluded_cases)} ({excluded_ids})")
    print(f"⚙️  Engines: {', '.join(engines)}")
    print("=======================================================\n")

    client = httpx.Client(timeout=60.0)

    # 1. Warm-up qua các ca
    print("⏳ Đang thực hiện warm-up connection và caches...")
    for i in range(args.warmup):
        c = cases[i % len(cases)]
        for e in engines:
            payload = {
                "subject": c["subject"],
                "action": c["action"],
                "resource": c["resource"],
                "engine": e,
            }
            try:
                client.post(f"{args.api_url}/authorize", json=payload)
            except Exception:
                pass
    print("✅ Warm-up hoàn tất!\n")

    # 2. Đo chính thức
    table_a = []
    table_b = []
    filter_summary = []

    for e in engines:
        print(f"🚀 Đang đo engine: {e.upper()} ({args.iterations} lần)...")
        lat_a = []
        lat_b = []
        error_count = 0
        zero_count = 0

        for i in range(args.iterations):
            c = cases[i % len(cases)]
            payload = {
                "subject": c["subject"],
                "action": c["action"],
                "resource": c["resource"],
                "engine": e,
            }
            try:
                resp = client.post(f"{args.api_url}/authorize", json=payload)
                body = resp.json() if resp.status_code == 200 else None
                kind, sample_a, sample_b = extract_valid_sample(resp.status_code, body)
                if kind == "ok":
                    lat_a.append(sample_a)
                    if sample_b is not None:
                        lat_b.append(sample_b)
                elif kind == "zero":
                    zero_count += 1
                else:
                    error_count += 1
            except Exception:
                error_count += 1

        if error_count > 0 or zero_count > 0:
            print(
                f"⚠️ {e.upper()}: Loại {error_count} mẫu lỗi (err_*/503/timeout) "
                f"và {zero_count} mẫu <= 0 ms trên {args.iterations} lần lặp."
            )
        filter_summary.append(
            f"- **{e.upper()}**: loại `{len(excluded_cases)}` ca không gọi engine ({excluded_ids}), "
            f"`{error_count}` mẫu lỗi (`err_*`), `{zero_count}` mẫu `<= 0 ms`; giữ `{len(lat_a)}` mẫu hợp lệ."
        )

        if not lat_a:
            print(f"❌ Không đo được dữ liệu cho engine {e}")
            continue

        p50_a = float(np.percentile(lat_a, 50))
        p90_a = float(np.percentile(lat_a, 90))
        p95_a = float(np.percentile(lat_a, 95))
        mean_a = float(np.mean(lat_a))
        min_a = float(np.min(lat_a))
        max_a = float(np.max(lat_a))

        p50_b = float(np.percentile(lat_b, 50)) if lat_b else 0.0
        p90_b = float(np.percentile(lat_b, 90)) if lat_b else 0.0
        p95_b = float(np.percentile(lat_b, 95)) if lat_b else 0.0

        table_a.append([
            e.upper(),
            len(lat_a),
            f"{min_a:.3f}",
            f"{mean_a:.3f}",
            f"{p50_a:.3f}",
            f"{p90_a:.3f}",
            f"{p95_a:.3f}",
            f"{max_a:.3f}",
        ])
        table_b.append([
            e.upper(),
            len(lat_b),
            f"{p50_b:.3f}",
            f"{p90_b:.3f}",
            f"{p95_b:.3f}",
        ])

        save_benchmark_to_db(
            {
                "engine": e,
                "n": len(lat_a),
                "warmup": args.warmup,
                "p50": round(p50_a, 3),
                "p90": round(p90_a, 3),
                "p95": round(p95_a, 3),
                "p50_e2e": round(p50_b, 3),
                "p90_e2e": round(p90_b, 3),
                "p95_e2e": round(p95_b, 3),
                "mean_ms": round(mean_a, 3),
                "min_ms": round(min_a, 3),
                "max_ms": round(max_a, 3),
                "config_json": {
                    "cpu": cpu_spec,
                    "ram": mem_spec,
                    "warmup": args.warmup,
                    "iterations": args.iterations,
                    "excluded_cases": [c.get("id") for c in excluded_cases],
                    "filtered_error_samples": error_count,
                    "filtered_zero_samples": zero_count,
                },
            }
        )

    headers_a = ["Engine", "Mẫu (N)", "Min (ms)", "Mean (ms)", "P50 (ms)", "P90 (ms)", "P95 (ms)", "Max (ms)"]
    headers_b = ["Engine", "Mẫu (N)", "P50 B (ms)", "P90 B (ms)", "P95 B (ms)"]
    rendered_a = tabulate(table_a, headers=headers_a, tablefmt="grid")
    rendered_b = tabulate(table_b, headers=headers_b, tablefmt="grid")

    print("\n--- Mốc (A): Thời gian gọi Engine (P95 chính) ---")
    print(rendered_a)
    print("\n--- Mốc (B): Thời gian trong Decision Core (chuẩn bị facts/entities + Engine) ---")
    print(rendered_b)

    for out_path in (args.out_evidence, "/app/evidence/FR-08/ket_qua_do_do_tre_p95.md"):
        try:
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as f:
                f.write("# Báo Cáo Đo Độ Trễ & Hiệu Năng Phân Quyền P95 (FR-08)\n\n")
                f.write(f"- **Ngày đo**: `{os.popen('date').read().strip()}`\n")
                f.write(f"- **Phần cứng thử nghiệm**: CPU `{cpu_spec}`, RAM `{mem_spec}`\n")
                f.write(f"- **Tham số đo**: Warm-up `{args.warmup}` lần, Lặp chính thức `N = {args.iterations}` lần / engine.\n\n")
                f.write("## Mốc (A): Thời gian Engine (`latency_ms` — P95 chính)\n\n```\n" + rendered_a + "\n```\n\n")
                f.write("## Mốc (B): Thời gian đầu-cuối trong Decision Core (`end_to_end_ms`)\n\n```\n" + rendered_b + "\n```\n\n")
                f.write("## Mẫu Bị Loại\n")
                for line in filter_summary:
                    f.write(line + "\n")
                f.write("\n## Ghi chú\n")
                f.write("- Không so sánh chung với Mốc (C) `request_total_ms` theo cảnh báo HD mục 12.\n")
                f.write("- Keycloak sử dụng Token Cache để chỉ đo bước thẩm định quyền UMA Ticket.\n")
            print(f"💾 Đã lưu kết quả đo p95 vào: {out_path}")
        except Exception as e:
            print(f"⚠️ Không thể ghi file {out_path}: {e}")


if __name__ == "__main__":
    main()
