"""Settings, read once from environment variables. Nothing secret has a default."""

from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    environment: Literal["development", "production"] = "development"
    database_url: str
    allow_registration: bool = True
    session_days: int = 30
    allowed_hosts: str = "localhost,127.0.0.1"
    log_level: str = "INFO"
    db_pool_size: int = 5
    max_body_bytes: int = 512 * 1024
    max_items_per_user: int = 5000

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def host_list(self) -> list[str]:
        return [h.strip() for h in self.allowed_hosts.split(",") if h.strip()]

    @model_validator(mode="after")
    def refuse_unsafe_production(self) -> "Settings":
        if self.is_production:
            if "change-me" in self.database_url:
                raise ValueError("The database password is still the example password")
            if "*" in self.host_list:
                raise ValueError("Set ALLOWED_HOSTS to your domain in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
