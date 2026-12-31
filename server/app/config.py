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

    # 存储（M0 迁移脚本读取旧 JSON 时使用）
    DATA_DIR: str = "data"
    # 本地上传头像目录（由 /uploads/avatars/<file> 公开读取）
    AVATAR_DIR: str = "data/uploads/avatars"
    AVATAR_MAX_BYTES: int = 2 * 1024 * 1024

    # 数据库（MySQL 8；SQLAlchemy 异步）
    DATABASE_URL: str = ""
    TEST_DATABASE_URL: str = ""
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_RECYCLE: int = 1800

    # 每日 3 组额度
    DAILY_GROUP_LIMIT: int = 3
    GENERATING_STALE_SECONDS: int = 300

    # 运维保护开关（非产品额度，方案 §4.10）
    HOURLY_LIMIT_PER_OPENID: int = 10
    DAILY_SESSION_CAP: int = 50


@lru_cache
def get_settings() -> Settings:
    return Settings()
