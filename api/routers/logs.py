from typing import Optional
from fastapi import APIRouter, Depends, Query

from api import db
from api.auth import AuthContext, get_current_user

router = APIRouter(prefix="/api", tags=["Audit Logs"])


@router.get("/logs")
def get_decision_logs(
    user: AuthContext = Depends(get_current_user),
    limit: int = Query(default=100, ge=1, le=500),
    engine: Optional[str] = Query(default=None),
    decision: Optional[str] = Query(default=None),
    source: Optional[str] = Query(default="app"),
    include_list_filter: bool = Query(default=False),
):
    clauses = []
    params = []

    if not include_list_filter:
        clauses.append("purpose != 'list_filter'")

    if engine:
        clauses.append("engine = %s")
        params.append(engine)
    if decision:
        clauses.append("decision = %s")
        params.append(decision)
    if source and source != "all":
        clauses.append("source = %s")
        params.append(source)

    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    params.append(limit)

    rows = db.fetch_all(
        f"""
        SELECT id, ts, subject, action, resource_type, resource_id,
               decision, reason, engine, latency_ms, end_to_end_ms,
               request_total_ms, source, purpose
        FROM decision_log
        {where_sql}
        ORDER BY id DESC
        LIMIT %s
        """,
        tuple(params),
    )

    items = [
        {
            **r,
            "ts": r["ts"].isoformat() if r["ts"] else None,
        }
        for r in rows
    ]
    return {"items": items, "count": len(items)}
