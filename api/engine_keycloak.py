import os
import time
from typing import Dict, Optional, Tuple

import httpx


class EngineKeycloak:
    """
    Adapter gọi Keycloak Authorization Services (UMA Ticket Grant, response_mode=decision).
    - Khi có bearer_token (từ người dùng thật qua FE / E2E / LMS): dùng trực tiếp token đó.
    - Khi không có bearer_token (gọi từ /authorize cho runner/benchmark): dùng password grant
      với LAB_DEMO_PASSWORD và cache token (chỉ phục vụ kịch bản kiểm thử lab).
    """

    def __init__(
        self,
        keycloak_url: Optional[str] = None,
        realm: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        password: Optional[str] = None,
    ):
        base_url = (
            keycloak_url
            or os.getenv("KEYCLOAK_INTERNAL_URL")
            or os.getenv("KEYCLOAK_URL", "http://keycloak:8080")
        ).rstrip("/")
        self.keycloak_url = base_url
        self.realm = realm or os.getenv("KEYCLOAK_REALM", "k6-lab")
        self.client_id = client_id or os.getenv("KEYCLOAK_CLIENT_ID", "k6-decision-api")
        self.client_secret = client_secret or os.getenv("KEYCLOAK_CLIENT_SECRET", "doi-bi-mat-lab")
        self.password = password or os.getenv("LAB_DEMO_PASSWORD", "Lab@2026!")
        self.token_url = f"{self.keycloak_url}/realms/{self.realm}/protocol/openid-connect/token"
        self.client = httpx.Client(timeout=10.0)
        self.token_cache: Dict[str, Optional[str]] = {}

    def get_user_token(self, username: str) -> Optional[str]:
        if username == "khach_la":
            return None

        if username in self.token_cache:
            return self.token_cache[username]

        payload = {
            "grant_type": "password",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "username": username,
            "password": self.password,
        }
        try:
            resp = self.client.post(self.token_url, data=payload)
            if resp.status_code == 200:
                token = resp.json().get("access_token")
                self.token_cache[username] = token
                return token
            return None
        except Exception as e:
            print(f"[EngineKeycloak] Warning: Failed to obtain token for {username}: {e}")
            return None

    def authorize(
        self,
        subject: str,
        action: str,
        resource_type: str,
        resource_id: str,
        bearer_token: Optional[str] = None,
    ) -> Tuple[str, float]:
        token = bearer_token or self.get_user_token(subject)
        if not token:
            return "deny", 0.0

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        payload = {
            "grant_type": "urn:ietf:params:oauth:grant-type:uma-ticket",
            "audience": self.client_id,
            "permission": f"{resource_id}#{action}",
            "response_mode": "decision",
        }

        start_time = time.perf_counter()
        try:
            resp = self.client.post(self.token_url, headers=headers, data=payload)
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            if resp.status_code == 200 and resp.json().get("result") is True:
                return "allow", elapsed_ms
            return "deny", elapsed_ms
        except Exception as e:
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            print(f"[EngineKeycloak] Error: {e}")
            return "deny", elapsed_ms
