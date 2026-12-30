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

    # OpenRouter (integracao reservada para uso futuro)
    OPENROUTER_API_KEY: SecretStr | None = None
    OPENROUTER_BASE_URL: Literal["https://openrouter.ai/api/v1"] = (
        "https://openrouter.ai/api/v1"
    )
    OPENROUTER_MODEL: str = "nvidia/nemotron-3-ultra-550b-a55b:free"
    OPENROUTER_TIMEOUT: int = Field(default=120, gt=0, le=600)

    # Ollama
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen3:4b"
    OLLAMA_TIMEOUT: int = Field(default=300, gt=0, le=600)
    OLLAMA_TEMPERATURE: float = Field(default=0.1, ge=0.0, le=2.0)
    OLLAMA_NUM_CTX: int = Field(default=8192, ge=2048, le=32768)
    OLLAMA_NUM_PREDICT: int = Field(default=2048, gt=0, le=8192)
    OLLAMA_THINK: bool = False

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

    @field_validator("OLLAMA_MODEL")
    @classmethod
    def validate_ollama_model(cls, value: str) -> str:
        """Valida o nome do modelo local."""

        value = value.strip()

        if not value:
            raise ValueError("O modelo Ollama deve ser informado.")

        return value

    @field_validator("OLLAMA_BASE_URL")
    @classmethod
    def validate_ollama_base_url(cls, value: str) -> str:
        """Restringe a integracao ao Ollama local."""

        value = value.strip().rstrip("/")

        allowed_urls = {
            "http://localhost:11434",
            "http://127.0.0.1:11434",
        }

        if value not in allowed_urls:
            raise ValueError("A URL do Ollama deve apontar para o servico local.")

        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
