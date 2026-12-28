"""POST /auth/wx-login。"""

from fastapi import APIRouter

from app.schemas.api import LoginData, LoginRequest
from app.services.auth_service import create_token, login_with_code

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/wx-login")
async def wx_login(body: LoginRequest) -> dict:
    openid = await login_with_code(body.code)
    token, expires_in = create_token(openid)
    data = LoginData(token=token, expiresIn=expires_in)
    return {"ok": True, "data": data.model_dump()}
