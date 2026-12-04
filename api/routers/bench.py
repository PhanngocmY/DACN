from fastapi import APIRouter, Depends

from api import db
from api.auth import AuthContext, get_current_user

router = APIRouter(prefix="/api", tags=["Benchmark"])


@router.get("/benchmark")
def get_benchmark_runs(user: AuthContext = Depends(get_current_user)):
    rows = db.fetch_all(
        """
        SELECT id, started_at, engine, n, warmup,
               p50, p90, p95, p50_e2e, p90_e2e, p95_e2e,
               mean_ms, min_ms, max_ms, config_json
        FROM benchmark_run
        ORDER BY started_at DESC, id DESC
        LIMIT 30
        """
    )

    items = [
        {
            **r,
            "started_at": r["started_at"].isoformat() if r["started_at"] else None,
        }
        for r in rows
    ]

    # Bản mới nhất cho mỗi engine
    latest_by_engine = {}
    for item in items:
        eng = item["engine"]
        if eng not in latest_by_engine:
            latest_by_engine[eng] = item

    return {
        "latest": list(latest_by_engine.values()),
        "history": items,
    }
