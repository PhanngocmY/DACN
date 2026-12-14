import os
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel

from api import db
from api.auth import AuthContext, get_current_user
from api.models import EnrollmentUpdateRequest
from api.pep import get_active_engine, set_active_engine
from scripts.sync_keycloak import sync_db_to_keycloak

router = APIRouter(prefix="/api/lab", tags=["Lab Tools"])


def _require_lab_mode():
    if os.getenv("LAB_MODE", "true").strip().lower() != "true":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lab endpoints bị tắt ngoài chế độ lab.",
        )


def _require_lab_admin(x_lab_admin_key: Optional[str] = Header(default=None, alias="X-Lab-Admin-Key")):
    _require_lab_mode()
    expected = os.getenv("LAB_ADMIN_KEY", "k6-lab-admin-key")
    if not x_lab_admin_key or x_lab_admin_key != expected:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Khóa quản trị lab (X-Lab-Admin-Key) không hợp lệ.",
        )


def _require_lecturer_or_admin(
    user: AuthContext = Depends(get_current_user),
    x_lab_admin_key: Optional[str] = Header(default=None, alias="X-Lab-Admin-Key"),
) -> AuthContext:
    _require_lab_mode()
    expected = os.getenv("LAB_ADMIN_KEY", "k6-lab-admin-key")
    if x_lab_admin_key and x_lab_admin_key == expected:
        return user
    if "giang_vien" in user.roles:
        return user
    row = db.fetch_one("SELECT role FROM app_user WHERE username = %s", (user.subject,))
    if row is not None and row.get("role") == "giang_vien":
        return user
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Chỉ giảng viên hoặc quản trị lab mới có quyền đổi engine mặc định.",
    )


@router.get("/engine")
def get_lab_engine(user: AuthContext = Depends(get_current_user)):
    _require_lab_mode()
    return {"engine": get_active_engine()}


class EngineSwitchRequest(BaseModel):
    engine: str


@router.post("/engine")
def set_lab_engine(
    body: EngineSwitchRequest,
    user: AuthContext = Depends(_require_lecturer_or_admin),
):
    _require_lab_mode()
    try:
        return {"engine": set_active_engine(body.engine)}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/catalog")
def get_resource_catalog(user: AuthContext = Depends(get_current_user)):
    """
    Trả danh sách mã & tên tài nguyên (không kèm dữ liệu người dùng khác)
    để FE có thể thử mở các tài nguyên ngoài quyền nhằm minh họa 403 + lý do NFR-04.
    """
    _require_lab_mode()
    syllabi = db.fetch_all("SELECT id, ten, khoa_ma AS khoa FROM syllabus ORDER BY id")
    courses = db.fetch_all("SELECT id, ten FROM course ORDER BY id")
    return {"syllabi": syllabi, "courses": courses}


@router.get("/enrollments")
def list_enrollments(
    user: AuthContext = Depends(get_current_user),
    _: None = Depends(_require_lab_admin),
):
    rows = db.fetch_all(
        """
        SELECT e.course_id, c.ten AS course_ten, e.username, u.ho_ten, e.status, e.updated_at
        FROM enrollment e
        JOIN course c ON c.id = e.course_id
        JOIN app_user u ON u.username = e.username
        ORDER BY e.course_id, e.username
        """
    )
    students = db.fetch_all(
        "SELECT username, ho_ten, khoa_ma AS khoa FROM app_user WHERE role = 'sinh_vien' ORDER BY username"
    )
    courses = db.fetch_all("SELECT id, ten FROM course ORDER BY id")
    return {
        "enrollments": [
            {**r, "updated_at": r["updated_at"].isoformat() if r["updated_at"] else None}
            for r in rows
        ],
        "students": students,
        "courses": courses,
    }


@router.post("/enrollments")
def upsert_enrollment(
    body: EnrollmentUpdateRequest,
    user: AuthContext = Depends(get_current_user),
    _: None = Depends(_require_lab_admin),
):
    if not db.fetch_one("SELECT id FROM course WHERE id = %s", (body.course_id,)):
        raise HTTPException(status_code=404, detail="Khóa học không tồn tại")
    if not db.fetch_one("SELECT username FROM app_user WHERE username = %s", (body.username,)):
        raise HTTPException(status_code=404, detail="Người dùng không tồn tại")

    db.execute(
        """
        INSERT INTO enrollment (course_id, username, status, updated_at)
        VALUES (%s, %s, %s, NOW())
        ON CONFLICT (course_id, username)
        DO UPDATE SET status = EXCLUDED.status, updated_at = NOW()
        """,
        (body.course_id, body.username, body.status),
    )

    sync_result = None
    sync_warning = None
    try:
        sync_result = sync_db_to_keycloak()
    except Exception as e:
        sync_warning = str(e)

    return {
        "status": "updated",
        "course_id": body.course_id,
        "username": body.username,
        "enrollment_status": body.status,
        "keycloak_sync": sync_result,
        "keycloak_sync_warning": sync_warning,
    }
