import json
import os
import time
from typing import Any, Dict, List, Optional, Tuple

try:
    import cedarpy
    from cedarpy import Decision
except ImportError:
    cedarpy = None
    Decision = None


class EngineCedar:
    def __init__(self, policies_path: Optional[str] = None):
        self.policies_path = policies_path or os.getenv(
            "CEDAR_POLICIES_PATH", "/app/policies/cedar/policies.cedar"
        )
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
                                "attrs": {},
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
        Thực thi phân quyền bằng Cedar nhúng (cedarpy) với entities sinh động từ DB.
        Trả về: (decision ["allow"|"deny"], latency_ms)
        """
        if not cedarpy:
            return "deny", 0.0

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
        except Exception:
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            return "deny", elapsed_ms
