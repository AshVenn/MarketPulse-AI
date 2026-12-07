from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from .companies import Company, default_companies

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FINBERT_REVISION = "0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031"
DEFAULT_REPORT_LANGUAGE = "en"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        env_prefix="MARKETPULSE_",
        extra="ignore",
    )

    database_path: Path = Path("data/marketpulse.sqlite3")
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )
    companies: list[Company] = Field(default_factory=default_companies, min_length=1)
    collection_timeout_seconds: float = Field(default=15, gt=0, le=60)
    collection_retries: int = Field(default=1, ge=0, le=3)
    collection_user_agent: str = Field(default="MarketPulseAI/0.1 (academic news research)", min_length=1)
    collection_lookback_days: int = Field(default=7, ge=1, le=90)
    collection_limit_per_source: int = Field(default=25, ge=1, le=50)
    finbert_revision: str = Field(default=FINBERT_REVISION, pattern=r"^[0-9a-f]{40}$")
    finbert_batch_size: int = Field(default=8, ge=1, le=64)
    finbert_max_tokens: int = Field(default=128, ge=8, le=512)
    sentiment_min_sample: int = Field(default=10, ge=1)
    report_language: Literal["en", "fr"] = DEFAULT_REPORT_LANGUAGE
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3:4b-instruct"
    ollama_temperature: float = Field(default=0.2, ge=0, le=2)
    ollama_num_ctx: int = Field(default=4096, ge=1024)
    ollama_num_predict: int = Field(default=512, ge=64)
    ollama_timeout_seconds: float = Field(default=120, gt=0, le=600)
    ollama_concurrency: int = Field(default=1, ge=1, le=4)

    @field_validator("ollama_base_url")
    @classmethod
    def local_ollama_url(cls, value):
        url = urlsplit(value)
        if (url.scheme != "http" or url.hostname not in {"127.0.0.1", "localhost", "::1"}
                or url.username is not None or url.query or url.fragment or url.path not in {"", "/"}):
            raise ValueError("Ollama requires a loopback HTTP URL")
        return value.rstrip("/")

    @field_validator("database_path")
    @classmethod
    def resolve_database_path(cls, path):
        return PROJECT_ROOT / path
