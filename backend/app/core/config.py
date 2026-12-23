from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    """Application settings loaded from environment variables / `.env`."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    environment: Literal["development", "staging", "production"] = "development"
    app_name: str = "Vocab AI API"
    log_level: str = "INFO"

    # CORS
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Database
    postgres_host: str = "127.0.0.1"
    postgres_port: int = Field(default=5432, ge=1, le=65535)
    postgres_db: str = "vocab_ai"
    postgres_user: str = "vocab_user"
    postgres_password: str = ""
    database_url: str = ""

    # JWT & Security
    jwt_secret_key: str = Field(..., min_length=32)
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    access_token_expire_minutes: int = Field(default=15, ge=5, le=60)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=30)

    # Rate Limiting
    rate_limit_default: str = "120/minute"
    rate_limit_auth: str = "10/minute"
    rate_limit_chat: str = "20/minute"

    # RAG & LLM
    llm_provider: Literal["ollama", "gemini", "openai"] = "ollama"
    embedding_provider: Literal["ollama", "gemini", "openai"] = "ollama"
    embedding_dim: int = Field(default=768, ge=128, le=4096)
    rag_top_k: int = Field(default=4, ge=1, le=12)

    ollama_base_url: str = "http://localhost:11434"
    ollama_chat_model: str = "llama3.2"
    ollama_embedding_model: str = "nomic-embed-text"

    gemini_api_key: str = "[ENCRYPTION_KEY]"
    gemini_chat_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "models/text-embedding-004"

    openai_api_key: str = ""
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"

    # Scraper & Scheduler
    scraper_enabled: bool = True
    scraper_hour_utc: int = Field(default=2, ge=0, le=23)
    scraper_minute_utc: int = Field(default=0, ge=0, le=59)
    scraper_start_urls: str = "https://www.merriam-webster.com/word-of-the-day"

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_secret_key(cls, value: str) -> str:
        stripped = value.strip()
        if len(stripped) < 32:
            raise ValueError(
                "JWT_SECRET_KEY must be at least 32 characters long. "
                "Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(48))\""
            )
        return stripped

    @model_validator(mode="after")
    def validate_database_and_cors(self) -> "Settings":
        if not self.database_url and not self.postgres_password:
            raise ValueError(
                "Set either DATABASE_URL or POSTGRES_PASSWORD in your environment/.env file."
            )
        origins = self.cors_origin_list
        if "*" in origins:
            raise ValueError(
                "Wildcard '*' is not allowed in CORS_ORIGINS when credentials are enabled."
            )
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def scraper_url_list(self) -> list[str]:
        return [url.strip() for url in self.scraper_start_urls.split(",") if url.strip()]

    @property
    def sqlalchemy_database_url(self) -> str:
        """Return a safe SQLAlchemy URL (uses URL.create to escape special chars)."""
        if self.database_url:
            return self.database_url
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        ).render_as_string(hide_password=False)


@lru_cache
def get_settings() -> Settings:
    return Settings()
