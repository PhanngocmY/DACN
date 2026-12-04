import time
from fastapi import APIRouter, Depends

from api import db
from api.auth import AuthContext, get_current_user
from api.decision_core import decision_core
from api.models import ContentUpdateRequest
from api.pep import enforce_resource_access, log_allowed_request, resolve_engine

router = APIRouter(prefix="/api/courses", tags=["Courses"])


@router.get("")
def list_courses(
    user: AuthContext = Depends(get_current_user),
    engine: str = Depends(resolve_engine),
):
    rows = db.fetch_all(
        """
        SELECT id, ten, noi_dung, updated_by, updated_at
        FROM course
        ORDER BY id
        """
    )

    visible = []
    for row in rows:
        res = decision_core.decide(
            subject=user.subject,
            action="view",
            resource_type="course",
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
                resource_type="course",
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


@router.get("/{course_id}")
def get_course(
    course_id: str,
    user: AuthContext = Depends(get_current_user),
    engine: str = Depends(resolve_engine),
):
    req_start = time.perf_counter()
    dec = enforce_resource_access(
        user=user,
        action="view",
        resource_type="course",
        resource_id=course_id,
        engine=engine,
        req_start=req_start,
    )

    row = db.fetch_one(
        """
        SELECT id, ten, noi_dung, updated_by, updated_at
        FROM course
        WHERE id = %s
        """,
        (course_id,),
    )
    # Tuyệt đối không trả danh sách sinh viên khác để đảm bảo NFR-04
    is_instructor = (
        db.fetch_one(
            "SELECT 1 FROM course_instructor WHERE course_id = %s AND username = %s",
            (course_id, user.subject),
        )
        is not None
    )
    req_total_ms = log_allowed_request(user, "view", "course", course_id, dec, req_start)

    return {
        **row,
        "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
        "can_edit": is_instructor,
        "authz": {
            "decision": dec["decision"],
            "reason": dec["reason"],
            "engine": dec["engine"],
            "latency_ms": dec["latency_ms"],
            "end_to_end_ms": dec["end_to_end_ms"],
            "request_total_ms": req_total_ms,
        },
    }


@router.put("/{course_id}")
def update_course(
    course_id: str,
    body: ContentUpdateRequest,
    user: AuthContext = Depends(get_current_user),
    engine: str = Depends(resolve_engine),
):
    req_start = time.perf_counter()
    dec = enforce_resource_access(
        user=user,
        action="edit",
        resource_type="course",
        resource_id=course_id,
        engine=engine,
        req_start=req_start,
    )

    if body.ten is not None:
        db.execute(
            """
            UPDATE course
            SET ten = %s, noi_dung = %s, updated_by = %s, updated_at = NOW()
            WHERE id = %s
            """,
            (body.ten, body.noi_dung, user.subject, course_id),
        )
    else:
        db.execute(
            """
            UPDATE course
            SET noi_dung = %s, updated_by = %s, updated_at = NOW()
            WHERE id = %s
            """,
            (body.noi_dung, user.subject, course_id),
        )

    row = db.fetch_one(
        """
        SELECT id, ten, noi_dung, updated_by, updated_at
        FROM course
        WHERE id = %s
        """,
        (course_id,),
    )
    req_total_ms = log_allowed_request(user, "edit", "course", course_id, dec, req_start)

    return {
        **row,
        "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
        "can_edit": True,
        "authz": {
            "decision": dec["decision"],
            "reason": dec["reason"],
            "engine": dec["engine"],
            "latency_ms": dec["latency_ms"],
            "end_to_end_ms": dec["end_to_end_ms"],
            "request_total_ms": req_total_ms,
        },
    }
