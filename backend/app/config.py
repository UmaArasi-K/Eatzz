"""Application settings, read from environment variables and the project `.env` file."""

import secrets
from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    api_version: str = "2024-08-01-preview"
    llm_model: str = "gpt-4.1-mini"
    # gpt-4.1-mini Global deployment list price, from the Azure OpenAI pricing page on 2026-12-27.
    llm_input_price_usd_per_million: float = 0.40
    llm_output_price_usd_per_million: float = 1.60

    database_url: str = f"sqlite:///{(PROJECT_ROOT / 'eatzz.db').as_posix()}"
    jwt_secret: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    access_token_ttl_minutes: int = 60 * 24 * 7
    mcp_server_url: str = "http://127.0.0.1:8000/mcp"
    dataset_dir: Path = PROJECT_ROOT / "twiggy_genie_v1"
    frontend_dist_dir: Path = PROJECT_ROOT / "frontend" / "dist"
    order_stage_seconds: int = 30
    confirmation_ttl_seconds: int = 600
    # Public demo credentials, listed in the README on purpose.
    demo_user_password: str = "eatzz-demo-2026"

    @field_validator("jwt_secret")
    @classmethod
    def replace_blank_secret_with_random_one(cls, configured_secret: str) -> str:
        return configured_secret or secrets.token_urlsafe(48)


@lru_cache
def get_settings() -> Settings:
    return Settings()
