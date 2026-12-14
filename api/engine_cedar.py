import json
import os
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx

from api.errors import EngineUnavailableError

try:
    import cedarpy
    from cedarpy import Decision
except ImportError:
    cedarpy = None
    Decision = None


class EngineCedar:
    def __init__(
        self,
        policies_path: Optional[str] = None,
        cedar_url: Optional[str] = None,
        backend: Optional[str] = None,
    ):
        self.policies_path = policies_path or os.getenv(
            "CEDAR_POLICIES_PATH", "/app/policies/cedar/policies.cedar"
        )
        self.cedar_url = (cedar_url or os.getenv("CEDAR_URL", "http://cedar-service:8182")).rstrip("/")
        self.backend = (backend or os.getenv("CEDAR_BACKEND", "http")).strip().lower()
        self.client = httpx.Client(timeout=5.0)
        self.policies_str = ""
        self._load_policies()

    def _load_policies(self) -> None:
        if os.path.exists(self.policies_path):
            with open(self.policies_path, "r", encoding="utf-8") as f:
                self.policies_str = f.read()

    @staticmethod
    def build_entities(
        subject: str,
        resource_type: str,
        resource_id: str,
        facts: Dict[str, Any],
    ) -> str:
        """
        Sinh tập Cedar entities động từ dữ kiện DB cho đúng thực thể liên quan đến yêu cầu.
        """
        entities: List[Dict[str, Any]] = []
        seen_users = set()

        user = facts.get("user")
        if user:
            entities.append(
                {
                    "uid": {"type": "User", "id": subject},
                    "attrs": {
                        "role": user.get("role", ""),
                        "khoa": user.get("khoa", ""),
                    },
                    "parents": [],
                }
            )
            seen_users.add(subject)

        res = facts.get("resource")
        res_type_lower = resource_type.lower()
        if res:
            if res_type_lower == "syllabus":
                entities.append(
                    {
                        "uid": {"type": "Syllabus", "id": resource_id},
                        "attrs": {"khoa": res.get("khoa", "")},
                        "parents": [],
                    }
                )
            elif res_type_lower == "course":
                instructors = res.get("instructors", [])
                enrolled = res.get("enrolled", [])
                for uid in instructors + enrolled:
                    if uid not in seen_users:
                        entities.append(
                            {
                                "uid": {"type": "User", "id": uid},
                                "attrs": {"role": "", "khoa": ""},
                                "parents": [],
                            }
                        )
                        seen_users.add(uid)

                entities.append(
                    {
                        "uid": {"type": "Course", "id": resource_id},
                        "attrs": {
                            "instructors": [
                                {"__entity": {"type": "User", "id": u}} for u in instructors
                            ],
                            "enrolled": [
                                {"__entity": {"type": "User", "id": u}} for u in enrolled
                            ],
                        },
                        "parents": [],
                    }
                )

        return json.dumps(entities, ensure_ascii=False)

    def authorize(
        self,
        subject: str,
        action: str,
        resource_type: str,
        resource_id: str,
        facts: Dict[str, Any],
    ) -> Tuple[str, float]:
        """
        Thực thi phân quyền bằng Cedar (http qua cedar-service hoặc embedded cedarpy).
        Trả về: (decision ["allow"|"deny"], latency_ms); raise EngineUnavailableError khi lỗi.
        """
        if self.backend == "embedded":
            return self._authorize_embedded(subject, action, resource_type, resource_id, facts)
        return self._authorize_http(subject, action, resource_type, resource_id, facts)

    def _authorize_http(
        self,
        subject: str,
        action: str,
        resource_type: str,
        resource_id: str,
        facts: Dict[str, Any],
    ) -> Tuple[str, float]:
        entities = json.loads(self.build_entities(subject, resource_type, resource_id, facts))
        payload = {
            "subject": subject,
            "action": action,
            "resource": {"type": resource_type.lower(), "id": resource_id},
            "entities": entities,
        }
        start_time = time.perf_counter()
        try:
            resp = self.client.post(f"{self.cedar_url}/v1/authorize", json=payload)
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            if resp.status_code >= 500:
                raise EngineUnavailableError("cedar", f"HTTP {resp.status_code}")
            if resp.status_code != 200:
                raise EngineUnavailableError("cedar", f"unexpected HTTP {resp.status_code}")
            body = resp.json()
            if not isinstance(body, dict) or not isinstance(body.get("allow"), bool):
                raise EngineUnavailableError("cedar", "invalid response body")
            return ("allow" if body["allow"] else "deny"), elapsed_ms
        except EngineUnavailableError:
            raise
        except Exception as e:
            raise EngineUnavailableError("cedar", e.__class__.__name__) from e

    def _authorize_embedded(
        self,
        subject: str,
        action: str,
        resource_type: str,
        resource_id: str,
        facts: Dict[str, Any],
    ) -> Tuple[str, float]:
        if not cedarpy:
            raise EngineUnavailableError("cedar", "cedarpy not installed")

        res_type = "Syllabus" if resource_type.lower() == "syllabus" else "Course"
        entities_str = self.build_entities(subject, resource_type, resource_id, facts)

        request = {
            "principal": f'User::"{subject}"',
            "action": f'Action::"{action}"',
            "resource": f'{res_type}::"{resource_id}"',
            "context": {},
        }

        start_time = time.perf_counter()
        try:
            result = cedarpy.is_authorized(
                request=request,
                policies=self.policies_str,
                entities=entities_str,
            )
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0

            if result.decision == Decision.Allow:
                return "allow", elapsed_ms
            return "deny", elapsed_ms
        except Exception as e:
            raise EngineUnavailableError("cedar", e.__class__.__name__) from e
