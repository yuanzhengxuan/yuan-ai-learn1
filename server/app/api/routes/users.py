"""GET /users/me：用户资料 + 概览统计 + 今日额度。"""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_current_openid, get_store
from app.services.stats_service import get_stats
from app.services.user_service import get_me
from app.storage.base import SessionStore

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
async def users_me(
    openid: Annotated[str, Depends(get_current_openid)],
    store: Annotated[SessionStore, Depends(get_store)],
) -> dict:
    data = await get_me(store, openid)
    return {"ok": True, "data": data}


@router.get("/me/stats")
async def users_me_stats(
    openid: Annotated[str, Depends(get_current_openid)],
    store: Annotated[SessionStore, Depends(get_store)],
) -> dict:
    data = await get_stats(store, openid)
    return {"ok": True, "data": data}
