from typing import Any, Dict, Optional
from api import db


def fetch_facts(subject: str, resource_type: str, resource_id: str) -> Dict[str, Any]:
    """
    Truy vấn dữ kiện từ PostgreSQL (nguồn dữ liệu duy nhất) cho cặp (subject, resource).
    """
    user_row = db.fetch_one(
        """
        SELECT username, ho_ten, role, khoa_ma AS khoa
        FROM app_user
        WHERE username = %s
        """,
        (subject,),
    )

    user_fact: Optional[Dict[str, Any]] = None
    if user_row:
        khoa_phu_rows = db.fetch_all(
            "SELECT khoa_ma FROM user_khoa_phu WHERE username = %s ORDER BY khoa_ma",
            (subject,),
        )
        user_fact = {
            "username": user_row["username"],
            "ho_ten": user_row["ho_ten"],
            "role": user_row["role"],
            "khoa": user_row["khoa"],
            "khoa_phu": [r["khoa_ma"] for r in khoa_phu_rows],
        }

    res_type_lower = resource_type.lower()
    resource_fact: Optional[Dict[str, Any]] = None

    if res_type_lower == "syllabus":
        syl_row = db.fetch_one(
            """
            SELECT id, khoa_ma AS khoa, ten, noi_dung, updated_by, updated_at
            FROM syllabus
            WHERE id = %s
            """,
            (resource_id,),
        )
        if syl_row:
            resource_fact = {
                "id": syl_row["id"],
                "khoa": syl_row["khoa"],
                "ten": syl_row["ten"],
                "noi_dung": syl_row["noi_dung"],
                "updated_by": syl_row["updated_by"],
                "updated_at": syl_row["updated_at"].isoformat() if syl_row["updated_at"] else None,
            }
    elif res_type_lower == "course":
        course_row = db.fetch_one(
            """
            SELECT id, ten, noi_dung, updated_by, updated_at
            FROM course
            WHERE id = %s
            """,
            (resource_id,),
        )
        if course_row:
            inst_rows = db.fetch_all(
                "SELECT username FROM course_instructor WHERE course_id = %s ORDER BY username",
                (resource_id,),
            )
            enr_rows = db.fetch_all(
                "SELECT username, status FROM enrollment WHERE course_id = %s ORDER BY username",
                (resource_id,),
            )
            enrolled_active = [r["username"] for r in enr_rows if r["status"] == "active"]
            enrolled_cancelled = [r["username"] for r in enr_rows if r["status"] == "cancelled"]
            resource_fact = {
                "id": course_row["id"],
                "ten": course_row["ten"],
                "noi_dung": course_row["noi_dung"],
                "updated_by": course_row["updated_by"],
                "updated_at": course_row["updated_at"].isoformat() if course_row["updated_at"] else None,
                "instructors": [r["username"] for r in inst_rows],
                "enrolled": enrolled_active,
                "cancelled": enrolled_cancelled,
            }

    return {
        "user": user_fact,
        "resource": resource_fact,
    }
