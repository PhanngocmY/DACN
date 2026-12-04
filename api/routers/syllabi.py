import time
from fastapi import APIRouter, Depends

from api import db
from api.auth import AuthContext, get_current_user
from api.decision_core import decision_core
from api.models import ContentUpdateRequest
from api.pep import enforce_resource_access, log_allowed_request, resolve_engine

router = APIRouter(prefix="/api/syllabi", tags=["Syllabi"])


@router.get("")
def list_syllabi(
    user: AuthContext = Depends(get_current_user),
    engine: str = Depends(resolve_engine),
):
    rows = db.fetch_all(
        """
        SELECT s.id, s.khoa_ma AS khoa, k.ten AS khoa_ten, s.ten, s.noi_dung, s.updated_by, s.updated_at
        FROM syllabus s
        JOIN khoa k ON k.ma = s.khoa_ma
        ORDER BY s.id
        """
    )

    visible = []
    for row in rows:
        res = decision_core.decide(
            subject=user.subject,
            action="view",
            resource_type="syllabus",
            resource_id=row["id"],
            engine=engine,
            bearer_token=user.token,
            source="app",
            purpose="list_filter",
        )
        if res["decision"] == "allow":
            edit_res = decision_core.decide(
                subject=user.subject,
                action="edit",
                resource_type="syllabus",
                resource_id=row["id"],
                engine=engine,
                bearer_token=user.token,
                source="app",
                purpose="list_filter",
            )
            visible.append(
                {
                    **row,
                    "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
                    "can_edit": edit_res["decision"] == "allow",
                }
            )

    return {"items": visible, "engine": engine}


@router.get("/{syllabus_id}")
def get_syllabus(
    syllabus_id: str,
    user: AuthContext = Depends(get_current_user),
    engine: str = Depends(resolve_engine),
):
    req_start = time.perf_counter()
    dec = enforce_resource_access(
        user=user,
        action="view",
        resource_type="syllabus",
        resource_id=syllabus_id,
        engine=engine,
        req_start=req_start,
    )

    row = db.fetch_one(
        """
        SELECT s.id, s.khoa_ma AS khoa, k.ten AS khoa_ten, s.ten, s.noi_dung, s.updated_by, s.updated_at
        FROM syllabus s
        JOIN khoa k ON k.ma = s.khoa_ma
        WHERE s.id = %s
        """,
        (syllabus_id,),
    )
    req_total_ms = log_allowed_request(user, "view", "syllabus", syllabus_id, dec, req_start)

    return {
        **row,
        "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
        "authz": {
            "decision": dec["decision"],
            "reason": dec["reason"],
            "engine": dec["engine"],
            "latency_ms": dec["latency_ms"],
            "end_to_end_ms": dec["end_to_end_ms"],
            "request_total_ms": req_total_ms,
        },
    }


@router.put("/{syllabus_id}")
def update_syllabus(
    syllabus_id: str,
    body: ContentUpdateRequest,
    user: AuthContext = Depends(get_current_user),
    engine: str = Depends(resolve_engine),
):
    req_start = time.perf_counter()
    dec = enforce_resource_access(
        user=user,
        action="edit",
        resource_type="syllabus",
        resource_id=syllabus_id,
        engine=engine,
        req_start=req_start,
    )

    if body.ten is not None:
        db.execute(
            """
            UPDATE syllabus
            SET ten = %s, noi_dung = %s, updated_by = %s, updated_at = NOW()
            WHERE id = %s
            """,
            (body.ten, body.noi_dung, user.subject, syllabus_id),
        )
    else:
        db.execute(
            """
            UPDATE syllabus
            SET noi_dung = %s, updated_by = %s, updated_at = NOW()
            WHERE id = %s
            """,
            (body.noi_dung, user.subject, syllabus_id),
        )

    row = db.fetch_one(
        """
        SELECT s.id, s.khoa_ma AS khoa, k.ten AS khoa_ten, s.ten, s.noi_dung, s.updated_by, s.updated_at
        FROM syllabus s
        JOIN khoa k ON k.ma = s.khoa_ma
        WHERE s.id = %s
        """,
        (syllabus_id,),
    )
    req_total_ms = log_allowed_request(user, "edit", "syllabus", syllabus_id, dec, req_start)

    return {
        **row,
        "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
        "authz": {
            "decision": dec["decision"],
            "reason": dec["reason"],
            "engine": dec["engine"],
            "latency_ms": dec["latency_ms"],
            "end_to_end_ms": dec["end_to_end_ms"],
            "request_total_ms": req_total_ms,
        },
    }
