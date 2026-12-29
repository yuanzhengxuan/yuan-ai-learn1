"""POST /auth/wx-login：登录并 upsert 用户档案。"""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_store
from app.schemas.api import LoginData, LoginRequest
from app.services.auth_service import create_token, login_with_code
from app.storage.base import SessionStore

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/wx-login")
async def wx_login(
    body: LoginRequest,
    store: Annotated[SessionStore, Depends(get_store)],
) -> dict:
    openid = await login_with_code(body.code)
    user = await store.upsert_user(openid, touch_login=True)
    token, expires_in = create_token(openid)
    data = LoginData(token=token, expiresIn=expires_in, user=user)
    return {"ok": True, "data": data.model_dump()}
