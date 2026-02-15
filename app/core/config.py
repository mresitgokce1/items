from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_PREFIX: str = "/api"
    SECRET_KEY: str = "change-me"

    DATABASE_URL: str = "postgresql+asyncpg://user:password@postgres:5432/dbname"
    TEST_DATABASE_URL: str = "postgresql+asyncpg://user:password@postgres:5432/test_dbname"

    REDIS_URL: str = "redis://redis:6379/0"

    JWT_SECRET_KEY: str = "change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    BCRYPT_ROUNDS: int = 12

    RATE_LIMIT_PER_MINUTE: int = 100
    LOGIN_RATE_LIMIT_PER_MINUTE: int = 5

    model_config = {"env_file": ".env.dev", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
