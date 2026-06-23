"""
ERP Service JWT/RBAC auth.

Roles and permissions:
  erp_admin    → full access (read + write + delete)
  erp_manager  → read + write claims/POs
  erp_viewer   → read-only all endpoints
  erp_service  → service-account role for FreightAI agent (read + submit claims)

FreightAI service account: username=freightai-service / password=service-secret
Human accounts for demo: admin/secret, manager/secret, viewer/secret
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel

from erp_service.config import erp_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Demo user registry (production: database)
ERP_USERS = {
    "admin": {
        "password": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",  # "secret"
        "role": "erp_admin",
    },
    "manager": {
        "password": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",
        "role": "erp_manager",
    },
    "viewer": {
        "password": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",
        "role": "erp_viewer",
    },
    # Service account used by FreightAI agentic app
    "freightai-service": {
        "password": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",
        "role": "erp_service",
    },
}

# Role → allowed actions
ROLE_PERMISSIONS: dict[str, set[str]] = {
    "erp_admin":   {"read_inventory", "read_po", "write_po", "read_claims", "write_claims", "delete_claims"},
    "erp_manager": {"read_inventory", "read_po", "write_po", "read_claims", "write_claims"},
    "erp_viewer":  {"read_inventory", "read_po", "read_claims"},
    "erp_service": {"read_inventory", "read_po", "read_claims", "write_claims"},
}


class ERPTokenPayload(BaseModel):
    sub: str
    role: str
    exp: Optional[datetime] = None


def create_erp_token(username: str, role: str, expires_minutes: int = 120) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
    return jwt.encode(
        {"sub": username, "role": role, "exp": expire},
        erp_settings.erp_jwt_secret,
        algorithm=erp_settings.erp_jwt_algorithm,
    )


def authenticate_erp_user(username: str, password: str) -> Optional[dict]:
    user = ERP_USERS.get(username)
    if not user:
        return None
    if not pwd_context.verify(password, user["password"]):
        return None
    return {"username": username, "role": user["role"]}


async def get_erp_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> ERPTokenPayload:
    try:
        payload = jwt.decode(
            credentials.credentials,
            erp_settings.erp_jwt_secret,
            algorithms=[erp_settings.erp_jwt_algorithm],
        )
        return ERPTokenPayload(sub=payload["sub"], role=payload["role"])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired ERP token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def require_permission(action: str):
    """Dependency: checks the caller's role has the required permission."""
    async def dependency(user: ERPTokenPayload = Depends(get_erp_user)) -> ERPTokenPayload:
        allowed = ROLE_PERMISSIONS.get(user.role, set())
        if action not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role}' does not have permission: {action}",
            )
        return user
    return dependency
