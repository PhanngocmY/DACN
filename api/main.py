import os
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api import db
from api.auth import AuthContext, get_current_user
from api.decision_core import decision_core
from api.errors import EngineUnavailableError
from api.models import AuthenticatedDecisionRequest, DecisionRequest, DecisionResponse
from api.pep import ForbiddenDecisionError, resolve_engine
from api.routers import bench, courses, lab, logs, me, syllabi


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.wait_for_db(max_retries=15, delay_s=1.0)
    yield
    db.close_pool()


app = FastAPI(
    title="Hệ Thống Mẫu Phân Quyền CTĐT K6 (Keycloak, OPA, Cedar)",
    description="BE FastAPI gồm Decision Core dùng chung, PEP ứng dụng CTĐT, đồng bộ dữ kiện DB và API tích hợp LMS.",
    version="2.0.0",
    lifespan=lifespan,
)

# Lưu ý bảo mật (Mục 9): Chỉ chấp nhận origin cấu hình trong lab; cần siết chặt khi chạy ngoài lab.
cors_origins_raw = os.getenv("CORS_ALLOW_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
cors_origins = [o.strip() for o in cors_origins_raw.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(EngineUnavailableError)
async def engine_unavailable_handler(_request: Request, exc: EngineUnavailableError):
    return JSONResponse(
        status_code=503,
        content={
            "decision": "error",
            "allow": False,
            "reason_code": "ENGINE_UNAVAILABLE",
            "engine": exc.engine,
            "detail": exc.detail,
        },
    )


@app.exception_handler(ForbiddenDecisionError)
async def forbidden_decision_handler(request: Request, exc: ForbiddenDecisionError):
    return JSONResponse(
        status_code=403,
        content={
            "decision": "deny",
            "reason": exc.reason,
            "detail": exc.reason,
            "engine": exc.engine,
            "latency_ms": exc.latency_ms,
            "end_to_end_ms": exc.end_to_end_ms,
        },
    )


@app.get("/health")
def health_check():
    db_ok = False
    try:
        row = db.fetch_one("SELECT 1 AS ok")
        db_ok = row is not None and row.get("ok") == 1
    except Exception:
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "db": db_ok,
        "engines": ["opa", "cedar", "keycloak"],
        "default_engine": os.getenv("AUTH_ENGINE", "opa"),
        "lab_mode": os.getenv("LAB_MODE", "true").lower() == "true",
    }


@app.post("/authorize", response_model=DecisionResponse)
def authorize(req: DecisionRequest):
    """
    Endpoint IF-01 dùng cho bộ chạy ca (run_cases.py) và benchmark (benchmark.py).
    """
    try:
        result = decision_core.decide(
            subject=req.subject,
            action=req.action,
            resource_type=req.resource.type,
            resource_id=req.resource.id,
            engine=req.engine,
            bearer_token=None,
            source="runner",
            purpose="runner",
            log_immediately=True,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return DecisionResponse(
        decision=result["decision"],
        reason=result["reason"],
        engine=result["engine"],
        latency_ms=result["latency_ms"],
        end_to_end_ms=result["end_to_end_ms"],
    )


@app.post("/api/authorize", response_model=DecisionResponse)
def authorize_with_jwt(
    req: AuthenticatedDecisionRequest,
    user: AuthContext = Depends(get_current_user),
    default_engine: str = Depends(resolve_engine),
):
    """
    Endpoint chuẩn hóa cho LMS Moodle và tích hợp ngoài (Mục 8):
    subject lấy từ Bearer JWT đã kiểm chữ ký, không nhận subject từ body.
    """
    req_start = time.perf_counter()
    chosen_engine = req.engine or default_engine
    try:
        result = decision_core.decide(
            subject=user.subject,
            action=req.action,
            resource_type=req.resource.type,
            resource_id=req.resource.id,
            engine=chosen_engine,
            bearer_token=user.token,
            source="app",
            purpose="app",
            log_immediately=False,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    req_total_ms = (time.perf_counter() - req_start) * 1000.0
    decision_core.audit_logger.log(
        subject=user.subject,
        action=req.action,
        resource_type=req.resource.type,
        resource_id=req.resource.id,
        decision=result["decision"],
        reason=result["reason"],
        engine=result["engine"],
        latency_ms=result["latency_ms"],
        end_to_end_ms=result["end_to_end_ms"],
        request_total_ms=req_total_ms,
        source="app",
        purpose="app",
    )

    return DecisionResponse(
        decision=result["decision"],
        reason=result["reason"],
        engine=result["engine"],
        latency_ms=result["latency_ms"],
        end_to_end_ms=result["end_to_end_ms"],
    )


app.include_router(me.router)
app.include_router(syllabi.router)
app.include_router(courses.router)
app.include_router(logs.router)
app.include_router(bench.router)
app.include_router(lab.router)
