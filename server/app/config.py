"""应用配置：从环境变量 / .env 读取（pydantic-settings）。"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # dev / prod；prod 禁用 DEV_FAKE_OPENID
    ENV: str = "dev"

    # DeepSeek
    DEEPSEEK_API_KEY: str = ""
    LLM_MODEL: str = "deepseek-chat"
    LLM_BASE_URL: str = "https://api.deepseek.com/v1"
    LLM_TIMEOUT_MS: int = 22_000

    # 微信
    WX_APPID: str = ""
    WX_APPSECRET: str = ""

    # JWT
    JWT_SECRET: str = "dev-only-secret-change-me-32chars-min"
    JWT_EXPIRES_HOURS: int = 72

    # 兜底登录（仅 dev）：AppID 未就绪时跑通业务
    DEV_FAKE_OPENID: str = "dev-fake-openid"

    # 存储
    DATA_DIR: str = "data"


@lru_cache
def get_settings() -> Settings:
    return Settings()
