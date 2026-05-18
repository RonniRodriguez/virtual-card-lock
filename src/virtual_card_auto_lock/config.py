from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str = (
        "postgresql+psycopg://vcal:vcal@localhost:5432/virtual_card_auto_lock"
    )
    use_postgres: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()
