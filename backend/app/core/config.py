from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str = "sqlite:///./jingning_dev.db"
    jwt_secret: str = "development-only-change-before-deploy-please"
    access_token_minutes: int = 60
    frontend_origins: str = "http://localhost:5173"
    app_env: str = "development"
    quote_expiry_days: int = 30
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

@lru_cache
def get_settings() -> "Settings":
    return Settings()

settings = get_settings()
