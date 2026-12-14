import json
import logging
import os
from datetime import datetime, timezone
from typing import Optional

from api import db

logger = logging.getLogger("api.audit")


class AuditLogger:
    def __init__(self, log_path: Optional[str] = None):
        self.log_path = log_path or os.getenv("AUDIT_JSONL_PATH", "/app/evidence/audit.jsonl")
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)

    def log(
        self,
        subject: str,
        action: str,
        resource_type: str,
        resource_id: str,
        decision: str,
        reason: str,
        engine: str,
        latency_ms: float,
        end_to_end_ms: Optional[float] = None,
        request_total_ms: Optional[float] = None,
        source: str = "runner",
        purpose: str = "app",
    ) -> None:
        now = datetime.now(timezone.utc)
        lat = round(float(latency_ms), 3)
        e2e = round(float(end_to_end_ms), 3) if end_to_end_ms is not None else None
        req_total = round(float(request_total_ms), 3) if request_total_ms is not None else None

        # 1. Ghi vào PostgreSQL decision_log
        try:
            db.execute(
                """
                INSERT INTO decision_log (
                    ts, subject, action, resource_type, resource_id,
                    decision, reason, engine, latency_ms, end_to_end_ms,
                    request_total_ms, source, purpose
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    now,
                    subject,
                    action,
                    resource_type,
                    resource_id,
                    decision,
                    reason,
                    engine,
                    lat,
                    e2e,
                    req_total,
                    source,
                    purpose,
                ),
            )
        except Exception as e:
            logger.warning("[AuditLogger] DB write failed: %s", e)

        # 2. Ghi JSONL làm bằng chứng FR-07 (tách list_filter và shadow để không lẫn bằng chứng)
        if purpose in ("list_filter", "shadow"):
            return

        entry = {
            "subject": subject,
            "action": action,
            "resource": resource_id,
            "resource_type": resource_type,
            "decision": decision,
            "reason": reason,
            "engine": engine,
            "ts": now.isoformat(),
            "latency_ms": lat,
            "end_to_end_ms": e2e,
            "request_total_ms": req_total,
            "source": source,
            "purpose": purpose,
        }
        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except Exception as e:
            logger.warning("[AuditLogger] File write failed (%s): %s", self.log_path, e)
