import os
from fastapi import APIRouter, Depends

from api import db
from api.auth import AuthContext, get_current_user
from api.decision_core import VALID_ENGINES

router = APIRouter(prefix="/api", tags=["Profile"])


@router.get("/me")
def get_me(user: AuthContext = Depends(get_current_user)):
    row = db.fetch_one(
        """
        SELECT u.username, u.ho_ten, u.role, u.khoa_ma, k.ten AS khoa_ten
        FROM app_user u
        JOIN khoa k ON k.ma = u.khoa_ma
        WHERE u.username = %s
        """,
        (user.subject,),
    )
    khoa_phu_rows = db.fetch_all(
        "SELECT khoa_ma FROM user_khoa_phu WHERE username = %s ORDER BY khoa_ma",
        (user.subject,),
    )

    lab_mode = os.getenv("LAB_MODE", "true").strip().lower() == "true"
    default_engine = os.getenv("AUTH_ENGINE", "opa").strip().lower()

    return {
        "username": user.subject,
        "ho_ten": row["ho_ten"] if row else user.subject,
        "role": row["role"] if row else (user.roles[0] if user.roles else "unknown"),
        "khoa": row["khoa_ma"] if row else user.khoa,
        "khoa_ten": row["khoa_ten"] if row else None,
        "khoa_phu": [r["khoa_ma"] for r in khoa_phu_rows],
        "jwt_roles": user.roles,
        "lab_mode": lab_mode,
        "default_engine": default_engine,
        "available_engines": list(VALID_ENGINES),
    }
