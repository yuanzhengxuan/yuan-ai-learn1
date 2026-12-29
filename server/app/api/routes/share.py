"""分享落地页公开接口：GET /share/{shareId}（免登录、脱敏）。"""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_store
from app.services.share_service import get_public_share
from app.storage.base import SessionStore

router = APIRouter(prefix="/share", tags=["share"])


@router.get("/{share_id}")
async def share_detail(
    share_id: str,
    store: Annotated[SessionStore, Depends(get_store)],
) -> dict:
    data = await get_public_share(store, share_id)
    return {"ok": True, "data": data}
