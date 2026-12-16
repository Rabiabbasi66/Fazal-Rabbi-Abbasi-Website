from pydantic import ConfigDict
from pydantic_settings import BaseSettings


CANONICAL_FRONTEND_ORIGIN = "https://fazal-rabbi-abbasi-website.vercel.app"
DEVELOPMENT_ORIGINS = [
    "http://localhost:5500",
    "http://127.0.0.1:5500",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]


class Settings(BaseSettings):
    """Application settings"""

    # App
    APP_NAME: str = "Portfolio API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "production"
    DEBUG: bool = False

    # CORS (leave empty to use the safe defaults in app.main)
    CORS_ORIGINS: str = ""

    # MongoDB
    MONGODB_URL: str = "mongodb://localhost:27017"
    DATABASE_NAME: str = "portfolio_db"

    # JWT (SECRET_KEY must be set in the environment/secret manager in production)
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Email
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""

    # Admin
    ADMIN_EMAIL: str = ""

    # RAG chat assistant (keys come from environment variables only)
    GEMINI_API_KEY: str = ""
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    GEMINI_CHAT_MODEL: str = "gemini-3.5-flash-lite"
    CHAT_TOP_K: int = 5
    CHAT_MAX_INPUT_CHARS: int = 500
    CHAT_DAILY_LIMIT: int = 200
    CHAT_TIMEOUT_SECONDS: float = 25.0
    CHAT_MAX_OUTPUT_TOKENS: int = 350

    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",   # Ignore extra variables in .env
    )


settings = Settings()
