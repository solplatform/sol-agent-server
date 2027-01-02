from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings from .env file."""

    APP_NAME: str = "SolAgent"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    # Minimum relevance score for chunks (0.0 = no cutoff).
    # For cosine collections score is in [-1, 1]; for old L2 collections — 0..1.
    RAG_MIN_SCORE: float = 0.0
    # For queries like "commands for step N", return all files for step N
    # (installer asks for k=4, but a step may have 5-11 command files).
    RAG_STEP_EXPANSION: bool = True

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    """Returns settings (cached)."""
    return Settings()
