
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    SUPABASE_URL: str
    SUPABASE_SECRET_KEY: str

    GROQ_API_KEY: str
    GROQ_MODEL: str = "openai/gpt-oss-120b"

    FRONTEND_URL: str = "http://localhost:3000"

    # Optional comma-separated additional frontend origins.
    ADDITIONAL_CORS_ORIGINS: str = ""

    ENVIRONMENT: str = "development"

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def cors_origins(self) -> list[str]:
        origins = [
            "http://localhost:3000",
            "http://localhost:3001",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:3001",
            self.FRONTEND_URL,
        ]

        additional = [
            origin.strip()
            for origin in self.ADDITIONAL_CORS_ORIGINS.split(",")
            if origin.strip()
        ]

        return list(dict.fromkeys(
            origin.rstrip("/")
            for origin in origins + additional
        ))


settings = Settings()
