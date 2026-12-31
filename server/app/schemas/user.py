"""用户 / 额度 / 统计 响应模型。"""

import re

from pydantic import BaseModel, Field, field_validator, model_validator

AVATAR_PATH_RE = re.compile(r"^/uploads/avatars/[0-9a-f]{32}\.(?:png|jpg|webp|gif)$")


class UserProfile(BaseModel):
    userId: str
    nickname: str
    avatarUrl: str = ""


class QuotaInfo(BaseModel):
    limit: int
    used: int
    remaining: int
    resetAt: str


class StatsOverview(BaseModel):
    totalSessions: int = 0
    totalAnswers: int = 0
    correctRate: int = 0
    wrongCount: int = 0


class UpdateProfileRequest(BaseModel):
    nickname: str | None = Field(default=None, max_length=20)
    avatarUrl: str | None = Field(default=None, max_length=512)

    @field_validator("nickname")
    @classmethod
    def validate_nickname(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("昵称不能为空")
        if len(value) > 20:
            raise ValueError("昵称最多 20 个字")
        return value

    @field_validator("avatarUrl")
    @classmethod
    def validate_avatar_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            return ""
        if value.startswith(("https://", "http://")) and not any(ch.isspace() for ch in value):
            return value
        if AVATAR_PATH_RE.fullmatch(value):
            return value
        raise ValueError("头像地址不合法")

    @model_validator(mode="after")
    def require_one_field(self) -> "UpdateProfileRequest":
        if self.nickname is None and self.avatarUrl is None:
            raise ValueError("至少要修改昵称或头像之一")
        return self
