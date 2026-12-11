import os
import time
from typing import Dict, Optional, Tuple

import httpx
from fastapi import HTTPException, status


class EngineKeycloak:
    """
    Adapter gọi Keycloak Authorization Services (UMA Ticket Grant, response_mode=decision).
    - Khi có bearer_token (từ người dùng thật qua FE / E2E / LMS): dùng trực tiếp token đó.
    - Khi không có bearer_token (gọi từ /authorize cho runner/benchmark): dùng password grant
      với LAB_DEMO_PASSWORD và cache token kèm thời điểm hết hạn (chỉ phục vụ kịch bản kiểm thử lab).
    """

    def __init__(
        self,
        keycloak_url: Optional[str] = None,
        realm: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        password: Optional[str] = None,
        timeout: Optional[float] = None,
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
        self.timeout = timeout if timeout is not None else float(os.getenv("KEYCLOAK_TIMEOUT", "45.0"))
        self.token_url = f"{self.keycloak_url}/realms/{self.realm}/protocol/openid-connect/token"
        self.client = httpx.Client(timeout=self.timeout)
        # username -> (access_token, expires_at_epoch)
        self.token_cache: Dict[str, Tuple[str, float]] = {}

    def _service_unavailable(self, detail: str) -> HTTPException:
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )

    def get_user_token(self, username: str, force_refresh: bool = False) -> Optional[str]:
        if username == "khach_la":
            return None

        if force_refresh:
            self.token_cache.pop(username, None)
        else:
            cached = self.token_cache.get(username)
            if cached is not None:
                cached_token, expires_at = cached
                if time.time() < expires_at:
                    return cached_token
                self.token_cache.pop(username, None)

        payload = {
            "grant_type": "password",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "username": username,
            "password": self.password,
        }
        try:
            resp = self.client.post(self.token_url, data=payload)
        except httpx.TimeoutException as e:
            raise self._service_unavailable(f"Keycloak timeout khi lấy token cho {username}: {e}")
        except httpx.RequestError as e:
            raise self._service_unavailable(f"Lỗi kết nối tới Keycloak khi lấy token cho {username}: {e}")

        if resp.status_code == 200:
            data = resp.json()
            token = data.get("access_token")
            if not token:
                raise self._service_unavailable("Keycloak trả về 200 nhưng thiếu access_token.")
            expires_in = float(data.get("expires_in", 300))
            refresh_margin = min(30.0, expires_in * 0.2)
            expires_at = time.time() + max(0.0, expires_in - refresh_margin)
            self.token_cache[username] = (token, expires_at)
            return token

        # Không cache None khi lấy token thất bại.
        # Nếu user không tồn tại (invalid_grant) thì trả None -> deny (ca LM09),
        # còn 5xx / lỗi khác thì ném 503.
        if resp.status_code == 400:
            try:
                err_code = resp.json().get("error")
            except Exception:
                err_code = None
            if err_code == "invalid_grant":
                return None

        raise self._service_unavailable(
            f"Keycloak trả HTTP {resp.status_code} khi lấy token cho {username}."
        )

    def _call_uma_decision(self, token: str, permission_str: str) -> Tuple[httpx.Response, float]:
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        payload = {
            "grant_type": "urn:ietf:params:oauth:grant-type:uma-ticket",
            "audience": self.client_id,
            "permission": permission_str,
            "response_mode": "decision",
        }
        start_time = time.perf_counter()
        try:
            resp = self.client.post(self.token_url, headers=headers, data=payload)
        except httpx.TimeoutException as e:
            raise self._service_unavailable(f"Keycloak timeout khi kiểm tra quyền ({permission_str}): {e}")
        except httpx.RequestError as e:
            raise self._service_unavailable(f"Lỗi mạng khi gọi Keycloak UMA ({permission_str}): {e}")
        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        return resp, elapsed_ms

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

        permission_str = f"{resource_id}#{action}"
        resp, elapsed_ms = self._call_uma_decision(token, permission_str)

        if resp.status_code == 401 and bearer_token is None:
            # Token cached bị hết hạn/thu hồi: xóa cache, xin lại và thử lại đúng 1 lần
            self.token_cache.pop(subject, None)
            refreshed_token = self.get_user_token(subject, force_refresh=True)
            if not refreshed_token:
                return "deny", elapsed_ms
            resp, elapsed_ms = self._call_uma_decision(refreshed_token, permission_str)

        if resp.status_code == 200 and resp.json().get("result") is True:
            return "allow", elapsed_ms

        if resp.status_code == 403:
            return "deny", elapsed_ms

        if resp.status_code == 401:
            raise self._service_unavailable("Keycloak từ chối token (401) sau khi thử lại.")

        raise self._service_unavailable(
            f"Keycloak trả về phản hồi không mong đợi (HTTP {resp.status_code}) khi thẩm định quyền."
        )
