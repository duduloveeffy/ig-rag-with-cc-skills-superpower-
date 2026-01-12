from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/ig_bot"
    REDIS_URL: str = "redis://localhost:6379/0"
    META_APP_SECRET: str = "your_app_secret"
    META_VERIFY_TOKEN: str = "your_verify_token"
    INSTAGRAM_ACCESS_TOKEN: str = "your_access_token"
    OPENAI_API_KEY: str = "your_openai_key"
    JWT_SECRET_KEY: str = "your_jwt_secret"

    class Config:
        env_file = ".env"


settings = Settings()