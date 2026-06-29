from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # OpenAI
    openai_api_key: str = "sk-placeholder"
    openai_model: str = "gpt-4o-mini"

    # Email
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    email_from: str = ""
    email_from_name: str = "VeggieBot"

    # App
    app_name: str = "VeggieBot"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "change-me-in-production"

    # Memory
    memory_ttl_seconds: int = 3600
    max_history_messages: int = 20

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
