"""POST /api/auth/token — ERP login endpoint."""
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from erp_service.auth import authenticate_erp_user, create_erp_token

router = APIRouter()


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str


@router.post("/auth/token", response_model=TokenResponse)
async def erp_login(req: LoginRequest) -> TokenResponse:
    user = authenticate_erp_user(req.username, req.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid ERP credentials",
        )
    token = create_erp_token(user["username"], user["role"])
    return TokenResponse(access_token=token, role=user["role"])
