import os
from dataclasses import dataclass
from typing import List, Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

security = HTTPBearer(auto_error=False)

_jwk_client: Optional[PyJWKClient] = None


def _get_jwks_url() -> str:
    internal_url = os.getenv("KEYCLOAK_INTERNAL_URL", "http://keycloak:8080").rstrip("/")
    realm = os.getenv("KEYCLOAK_REALM", "k6-lab")
    return f"{internal_url}/realms/{realm}/protocol/openid-connect/certs"


def _get_expected_issuer() -> str:
    public_url = os.getenv("KEYCLOAK_PUBLIC_URL", "http://localhost:8080").rstrip("/")
    realm = os.getenv("KEYCLOAK_REALM", "k6-lab")
    return f"{public_url}/realms/{realm}"


def get_jwk_client() -> PyJWKClient:
    global _jwk_client
    if _jwk_client is None:
        _jwk_client = PyJWKClient(_get_jwks_url(), cache_keys=True, lifespan=300)
    return _jwk_client


@dataclass
class AuthContext:
    subject: str
    roles: List[str]
    khoa: Optional[str]
    token: str


def verify_bearer_token(raw_token: str) -> AuthContext:
    try:
        jwk_client = get_jwk_client()
        signing_key = jwk_client.get_signing_key_from_jwt(raw_token)
        payload = jwt.decode(
            raw_token,
            signing_key.key,
            algorithms=["RS256"],
            issuer=_get_expected_issuer(),
            options={"verify_aud": False},
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token đã hết hạn, vui lòng đăng nhập lại.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token không hợp lệ hoặc không xác thực được chữ ký.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    subject = payload.get("preferred_username")
    if not subject:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token thiếu thông tin preferred_username.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    roles = payload.get("realm_access", {}).get("roles", [])
    khoa = payload.get("khoa")
    return AuthContext(subject=subject, roles=roles, khoa=khoa, token=raw_token)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> AuthContext:
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Yêu cầu thiếu Bearer token xác thực.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return verify_bearer_token(credentials.credentials)
