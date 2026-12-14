import os
import time
from typing import Any, Dict, Optional, Tuple

import httpx

from api.errors import EngineUnavailableError


class EngineOPA:
    def __init__(self, opa_url: Optional[str] = None):
        self.opa_url = opa_url or os.getenv("OPA_URL", "http://opa:8181/v1/data/authz/allow")
        self.client = httpx.Client(timeout=5.0)

    def authorize(
        self,
        subject: str,
        action: str,
        resource_type: str,
        resource_id: str,
        facts: Dict[str, Any],
    ) -> Tuple[str, float]:
        """
        Gửi yêu cầu phân quyền kèm dữ kiện từ DB (Hướng A: input.facts) tới OPA server.
        Trả về: (decision ["allow"|"deny"], latency_ms)
        """
        payload = {
            "input": {
                "subject": subject,
                "action": action,
                "resource": {
                    "type": resource_type.lower(),
                    "id": resource_id,
                },
                "facts": facts,
            }
        }

        start_time = time.perf_counter()
        try:
            resp = self.client.post(self.opa_url, json=payload)
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0

            if resp.status_code >= 500:
                raise EngineUnavailableError("opa", f"HTTP {resp.status_code}")
            if resp.status_code == 200 and resp.json().get("result") is True:
                return "allow", elapsed_ms
            return "deny", elapsed_ms
        except EngineUnavailableError:
            raise
        except Exception as e:
            raise EngineUnavailableError("opa", e.__class__.__name__) from e
