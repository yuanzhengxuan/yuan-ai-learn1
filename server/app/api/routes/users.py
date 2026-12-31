"""用户资料、统计与头像昵称设置。"""

from typing import Annotated

from fastapi import APIRouter, Depends, File, UploadFile

from app.api.deps import get_current_openid, get_store
from app.schemas.user import UpdateProfileRequest
from app.services.stats_service import get_stats
from app.services.user_service import get_me, save_avatar, update_me
from app.storage.base import SessionStore

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
async def users_me(
    openid: Annotated[str, Depends(get_current_openid)],
    store: Annotated[SessionStore, Depends(get_store)],
) -> dict:
    data = await get_me(store, openid)
    return {"ok": True, "data": data}


@router.patch("/me")
async def update_users_me(
    payload: UpdateProfileRequest,
    openid: Annotated[str, Depends(get_current_openid)],
    store: Annotated[SessionStore, Depends(get_store)],
) -> dict:
    data = await update_me(store, openid, payload)
    return {"ok": True, "data": data}


@router.post("/me/avatar")
async def upload_users_me_avatar(
    _openid: Annotated[str, Depends(get_current_openid)],
    file: Annotated[UploadFile, File()],
) -> dict:
    data = await save_avatar(file)
    return {"ok": True, "data": data}


@router.get("/me/stats")
async def users_me_stats(
    openid: Annotated[str, Depends(get_current_openid)],
    store: Annotated[SessionStore, Depends(get_store)],
) -> dict:
    data = await get_stats(store, openid)
    return {"ok": True, "data": data}
