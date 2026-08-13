from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    DATABASE_URL: str
    ASYNC_DATABASE_URL: str
    JWT_SECRET_KEY: str = "your-secret-key-change-this-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    @property
    def database_url(self):
        return make_url(self.DATABASE_URL)

    @property
    def async_database_url(self):
        return make_url(self.ASYNC_DATABASE_URL)
    

@lru_cache()
def get_settings() -> Settings:
    return Settings()