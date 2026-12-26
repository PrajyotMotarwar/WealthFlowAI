```python
from decimal import Decimal
from functools import lru_cache
from typing import List

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "WealthFlow AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-secret-key-change-in-local-env"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Database
    DATABASE_URL: str = (
        "postgresql+psycopg2://wealthflow:wealthflow_secret@localhost:5432/wealthflow_db"
    )

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # LLM
    LLM_PROVIDER: str = "ollama"
    GOOGLE_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"

    # Market Data APIs
    MASSIVE_API_KEY: str = ""
    EODHD_API_KEY: str = ""
    FINNHUB_API_KEY: str = ""
    MARKETAUX_API_KEY: str = ""

    # Paper Trading
    DEFAULT_VIRTUAL_CASH_INR: Decimal = Decimal("1000000.00")
    PAPER_TRADING_ONLY: bool = True

    @property
    def cors_origins_list(self) -> List[str]:
        return [
            o.strip()
            for o in self.CORS_ORIGINS.split(",")
            if o.strip()
        ]

    @model_validator(mode="after")
    def validate_production_settings(self):
        if self.APP_ENV.lower() == "production":
            if "localhost" in self.DATABASE_URL or "127.0.0.1" in self.DATABASE_URL:
                raise ValueError(
                    "Production DATABASE_URL cannot point to localhost. "
                    "Configure your Render PostgreSQL Internal Database URL."
                )

            if self.SECRET_KEY == "dev-secret-key-change-in-local-env":
                raise ValueError(
                    "Change SECRET_KEY in production."
                )

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
```
