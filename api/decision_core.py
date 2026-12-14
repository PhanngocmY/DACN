import os
import time
from typing import Any, Dict, Optional

from api.audit import AuditLogger
from api.engine_cedar import EngineCedar
from api.engine_keycloak import EngineKeycloak
from api.engine_opa import EngineOPA
from api.errors import EngineUnavailableError
from api.facts import fetch_facts
from api.reason_helper import ReasonHelper

VALID_ENGINES = ("opa", "cedar", "keycloak")


class DecisionCore:
    """
    Lõi quyết định dùng chung cho cả endpoint /authorize, /api/authorize và lớp PEP ứng dụng.
    Đo tách biệt Mốc A (latency_ms: thời gian gọi engine) và Mốc B (end_to_end_ms: từ đầu core tới khi engine trả xong).
    """

    def __init__(self) -> None:
        self.reason_helper = ReasonHelper()
        self.audit_logger = AuditLogger()
        self.engine_opa = EngineOPA()
        self.engine_cedar = EngineCedar()
        self.engine_keycloak = EngineKeycloak()

    def _run_engine(
        self,
        engine: str,
        subject: str,
        action: str,
        resource_type: str,
        resource_id: str,
        facts: Dict[str, Any],
        bearer_token: Optional[str],
    ):
        if engine == "opa":
            return self.engine_opa.authorize(subject, action, resource_type, resource_id, facts)
        if engine == "cedar":
            return self.engine_cedar.authorize(subject, action, resource_type, resource_id, facts)
        if engine == "keycloak":
            return self.engine_keycloak.authorize(
                subject, action, resource_type, resource_id, bearer_token=bearer_token
            )
        raise ValueError(f"Engine '{engine}' không được hỗ trợ.")

    def decide(
        self,
        subject: str,
        action: str,
        resource_type: str,
        resource_id: str,
        engine: str,
        bearer_token: Optional[str] = None,
        source: str = "runner",
        purpose: str = "app",
        log_immediately: bool = True,
        request_total_ms: Optional[float] = None,
    ) -> Dict[str, Any]:
        if engine not in VALID_ENGINES:
            raise ValueError(f"Engine '{engine}' không được hỗ trợ.")

        b_start = time.perf_counter()
        facts = fetch_facts(subject, resource_type, resource_id)

        try:
            decision, latency_ms = self._run_engine(
                engine=engine,
                subject=subject,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                facts=facts,
                bearer_token=bearer_token,
            )
        except EngineUnavailableError as exc:
            end_to_end_ms = (time.perf_counter() - b_start) * 1000.0
            self.audit_logger.log(
                subject=subject,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                decision="error",
                reason=f"ENGINE_UNAVAILABLE: {exc.detail}",
                engine=engine,
                latency_ms=0.0,
                end_to_end_ms=end_to_end_ms,
                request_total_ms=request_total_ms,
                source=source,
                purpose=purpose,
            )
            raise
        end_to_end_ms = (time.perf_counter() - b_start) * 1000.0

        reason = self.reason_helper.evaluate_reason(
            subject=subject,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            decision=decision,
            facts=facts,
        )

        # Chế độ bóng (SHADOW_ENGINES): chạy thêm engine khác chỉ để ghi đối chiếu
        shadow_raw = os.getenv("SHADOW_ENGINES", "").strip()
        if shadow_raw and purpose != "list_filter":
            for shadow_eng in [s.strip() for s in shadow_raw.split(",") if s.strip()]:
                if shadow_eng in VALID_ENGINES and shadow_eng != engine:
                    try:
                        s_dec, s_lat = self._run_engine(
                            engine=shadow_eng,
                            subject=subject,
                            action=action,
                            resource_type=resource_type,
                            resource_id=resource_id,
                            facts=facts,
                            bearer_token=bearer_token,
                        )
                        s_reason = self.reason_helper.evaluate_reason(
                            subject, action, resource_type, resource_id, s_dec, facts=facts
                        )
                        self.audit_logger.log(
                            subject=subject,
                            action=action,
                            resource_type=resource_type,
                            resource_id=resource_id,
                            decision=s_dec,
                            reason=s_reason,
                            engine=shadow_eng,
                            latency_ms=s_lat,
                            end_to_end_ms=None,
                            request_total_ms=None,
                            source=source,
                            purpose="shadow",
                        )
                    except Exception as ex:
                        print(f"[ShadowEngine:{shadow_eng}] Warning: {ex}")

        if log_immediately:
            self.audit_logger.log(
                subject=subject,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                decision=decision,
                reason=reason,
                engine=engine,
                latency_ms=latency_ms,
                end_to_end_ms=end_to_end_ms,
                request_total_ms=request_total_ms,
                source=source,
                purpose=purpose,
            )

        return {
            "decision": decision,
            "reason": reason,
            "engine": engine,
            "latency_ms": round(latency_ms, 3),
            "end_to_end_ms": round(end_to_end_ms, 3),
            "facts": facts,
        }


decision_core = DecisionCore()
