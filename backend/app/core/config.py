from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, SecretStr


ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
        model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env", extra="ignore", hide_input_in_errors=True
    )

        gemini_api_key: SecretStr = Field(min_length=1)
        gemini_model: str = Field(min_length=1)

        database_url: SecretStr = SecretStr("")


@lru_cache
def get_settings() -> Settings:
    return Settings()