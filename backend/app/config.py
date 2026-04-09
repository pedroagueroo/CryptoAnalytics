"""
config.py - Configuración centralizada del sistema.

Usa pydantic-settings para leer variables de entorno
desde .env y validarlas automáticamente.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://usuario:password@localhost:5432/trading_system"

    # APIs externas
    coingecko_base_url: str = "https://api.coingecko.com/api/v3"
    alpha_vantage_api_key: str = ""

    # Scheduler
    daily_analysis_hour: int = 10
    daily_analysis_minute: int = 5

    # App
    app_env: str = "development"
    app_port: int = 8000

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """
    Singleton: carga settings una sola vez y las cachea.
    Así no lee el .env en cada request.
    """
    return Settings()
