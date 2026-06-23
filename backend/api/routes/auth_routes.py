"""POST /api/auth/token — get a JWT for demo users."""
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from backend.api.auth import authenticate_user, create_access_token

router = APIRouter()


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str


@router.post("/auth/token", response_model=TokenResponse)
async def login(req: LoginRequest) -> TokenResponse:
    user = authenticate_user(req.username, req.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = create_access_token(user["username"], user["role"])
    return TokenResponse(access_token=token, role=user["role"])
