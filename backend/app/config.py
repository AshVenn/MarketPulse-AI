from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from .companies import Company, default_companies

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FINBERT_REVISION = "0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031"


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

    @field_validator("database_path")
    @classmethod
    def resolve_database_path(cls, path: Path) -> Path:
        return PROJECT_ROOT / path
