from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./agent_platform.db"
    ANTHROPIC_API_KEY: str
    GITHUB_TOKEN: str
    GITHUB_REPO_OWNER: str
    LOG_LEVEL: str = "INFO"
    
    # Milestone 2: Telegram Integration
    TELEGRAM_BOT_TOKEN: str
    TELEGRAM_CHAT_ID: str

    class Config:
        env_file = ".env"

settings = Settings()
