from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    # ==============================================
    # APP
    # ==============================================

    APP_NAME: str = "Savings AI Platform"

    APP_VERSION: str = "1.0.0"

    ENVIRONMENT: str = Field(
        default="development"
    )

    DEBUG: bool = Field(
        default=True
    )

    # ==============================================
    # DATABASE
    # ==============================================

    DATABASE_URL: str

    # Ejemplo:
    # postgresql+asyncpg://user:password@postgres:5432/savings_db

    # ==============================================
    # JWT
    # ==============================================

    SECRET_KEY: str

    ALGORITHM: str = Field(
        default="HS256"
    )

    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=60
    )

    # ==============================================
    # CORS
    # ==============================================

    BACKEND_CORS_ORIGINS: str = (
        "http://localhost:3000,http://localhost:5173"
    )

    # ==============================================
    # ML
    # ==============================================

    CLASSIFIER_MODEL_PATH: str = Field(
        default="/models/classifier"
    )

    CLASSIFIER_MODEL_VERSION: str = Field(
        default="0.2.0"
    )

    FORECAST_MODEL_PATH: str = Field(
        default="/models/forecasting"
    )

    # ==============================================
    # FILES
    # ==============================================

    UPLOAD_DIR: str = Field(
        default="uploads"
    )

    MAX_UPLOAD_SIZE_MB: int = Field(
        default=10
    )

    # ==============================================
    # LOGGING
    # ==============================================

    LOG_LEVEL: str = Field(
        default="INFO"
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()