from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env", extra="ignore", hide_input_in_errors=True
    )

    gemini_api_key: SecretStr = Field(min_length=1)
    gemini_model: str = Field(min_length=1)
    database_url: SecretStr = Field(min_length=1)

    gemini_embedding_model: str = "gemini-embedding-2"
    jwt_secret: SecretStr = Field(min_length=32)
    cookie_secure: bool = False
    llm_timeout_seconds: float = Field(default=60, gt=0)
    llm_max_attempts: int = Field(default=3, ge=1, le=5)
    log_level: str = "INFO"
    history_max_messages: int = Field(default=20, ge=2, multiple_of=2)


@lru_cache
def get_settings() -> Settings:
    return Settings()
