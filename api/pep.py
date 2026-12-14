import os
import time
from typing import Any, Dict, Optional

from fastapi import Header, HTTPException, status

from api import db
from api.auth import AuthContext
from api.decision_core import VALID_ENGINES, decision_core


class ForbiddenDecisionError(Exception):
    def __init__(self, reason: str, engine: str, latency_ms: float, end_to_end_ms: float):
        self.reason = reason
        self.engine = engine
        self.latency_ms = latency_ms
        self.end_to_end_ms = end_to_end_ms


_active_engine: Optional[str] = None


def get_active_engine() -> str:
    env_engine = os.getenv("AUTH_ENGINE", "opa").strip().lower()
    engine = (_active_engine or env_engine).strip().lower()
    return engine if engine in VALID_ENGINES else "opa"


def set_active_engine(engine: str) -> str:
    global _active_engine
    chosen = engine.strip().lower()
    if chosen not in VALID_ENGINES:
        raise ValueError(f"Engine '{engine}' không được hỗ trợ.")
    _active_engine = chosen
    return chosen


def resolve_engine(x_auth_engine: Optional[str] = Header(default=None, alias="X-Auth-Engine")) -> str:
    """
    Xác định engine thực thi:
    - Mặc định lấy engine đang chọn ở runtime (khởi tạo từ AUTH_ENGINE).
    - Header X-Auth-Engine chỉ có hiệu lực khi LAB_MODE=true và chỉ nhận opa|cedar|keycloak.
    """
    lab_mode = os.getenv("LAB_MODE", "true").strip().lower() == "true"

    if x_auth_engine and lab_mode:
        chosen = x_auth_engine.strip().lower()
        if chosen not in VALID_ENGINES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Header X-Auth-Engine không hợp lệ. Chỉ chấp nhận: {', '.join(VALID_ENGINES)}.",
            )
        return chosen

    return get_active_engine()


def _resource_exists(resource_type: str, resource_id: str) -> bool:
    if resource_type == "syllabus":
        return db.fetch_one("SELECT id FROM syllabus WHERE id = %s", (resource_id,)) is not None
    if resource_type == "course":
        return db.fetch_one("SELECT id FROM course WHERE id = %s", (resource_id,)) is not None
    return False


def enforce_resource_access(
    user: AuthContext,
    action: str,
    resource_type: str,
    resource_id: str,
    engine: str,
    req_start: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Policy Enforcement Point (PEP):
    1. Kiểm tra tài nguyên tồn tại -> nếu không có trả 404.
    2. Gọi decision_core để hỏi engine (OPA/Cedar/Keycloak).
    3. Nếu deny -> ghi decision_log kèm request_total_ms (Mốc C) và ném ForbiddenDecisionError (403).
    4. Nếu allow -> trả kết quả để router thực thi nghiệp vụ rồi ghi log hoàn chỉnh.
    """
    start = req_start or time.perf_counter()

    if not _resource_exists(resource_type, resource_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tài nguyên {resource_type}:{resource_id} không tồn tại.",
        )

    result = decision_core.decide(
        subject=user.subject,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        engine=engine,
        bearer_token=user.token,
        source="app",
        purpose="app",
        log_immediately=False,
    )

    if result["decision"] != "allow":
        req_total_ms = (time.perf_counter() - start) * 1000.0
        decision_core.audit_logger.log(
            subject=user.subject,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            decision="deny",
            reason=result["reason"],
            engine=engine,
            latency_ms=result["latency_ms"],
            end_to_end_ms=result["end_to_end_ms"],
            request_total_ms=req_total_ms,
            source="app",
            purpose="app",
        )
        raise ForbiddenDecisionError(
            reason=result["reason"],
            engine=engine,
            latency_ms=result["latency_ms"],
            end_to_end_ms=result["end_to_end_ms"],
        )

    return result


def log_allowed_request(
    user: AuthContext,
    action: str,
    resource_type: str,
    resource_id: str,
    decision_result: Dict[str, Any],
    req_start: float,
) -> float:
    req_total_ms = (time.perf_counter() - req_start) * 1000.0
    decision_core.audit_logger.log(
        subject=user.subject,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        decision="allow",
        reason=decision_result["reason"],
        engine=decision_result["engine"],
        latency_ms=decision_result["latency_ms"],
        end_to_end_ms=decision_result["end_to_end_ms"],
        request_total_ms=req_total_ms,
        source="app",
        purpose="app",
    )
    return round(req_total_ms, 3)
