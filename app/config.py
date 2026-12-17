from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Настройки приложения из .env файла."""

    APP_NAME: str = "SolAgent"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    # Минимальный relevance score для чанков (0.0 = без отсечения).
    # Для cosine-коллекций score в [-1, 1]; для старых L2-коллекций — 0..1.
    RAG_MIN_SCORE: float = 0.0
    # Для запросов вида "commands for step N" возвращать все файлы шага N
    # (установщик просит k=4, но у шага может быть 5-11 файлов команд).
    RAG_STEP_EXPANSION: bool = True

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    """Возвращает настройки (кэшируются)."""
    return Settings()
