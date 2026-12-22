"""Configuracoes da aplicacao."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Aplicacao
    APP_NAME: str = "Constituicao Simples"
    APP_ENV: Literal["development", "testing", "production"] = "development"
    DEBUG: bool = False

    # Banco de dados
    DATABASE_URL: str

    # Frontend
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]

    # OpenRouter
    OPENROUTER_API_KEY: SecretStr | None = None
    OPENROUTER_BASE_URL: Literal["https://openrouter.ai/api/v1"] = (
        "https://openrouter.ai/api/v1"
    )
    OPENROUTER_MODEL: str = "nvidia/nemotron-3-ultra-550b-a55b:free"
    OPENROUTER_TIMEOUT: int = Field(default=120, gt=0, le=600)

    # Geracao antecipada
    AI_GENERATION_ENABLED: bool = True
    AI_REVIEW_ENABLED: bool = True
    AI_BATCH_SIZE: int = 5
    AI_MAX_RETRIES: int = 3

    # Publicacao
    AUTO_PUBLISH_AI_CONTENT: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @field_validator("OPENROUTER_MODEL")
    @classmethod
    def validate_free_model(cls, value: str) -> str:
        """Permite apenas variantes gratuitas."""

        value = value.strip()

        if not value.endswith(":free"):
            raise ValueError("Apenas modelos gratuitos do OpenRouter sao permitidos.")

        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
