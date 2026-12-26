from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "RouteBite AI API"
    app_env: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    database_url: str = "postgresql+psycopg://routebite:routebite@localhost:5432/routebite"

    maps_provider: Literal["mock", "google"] = "mock"
    google_maps_api_key: str = ""
    google_api_timeout_seconds: float = 10.0

    default_route_radius_km: float = 5.0
    max_route_radius_km: float = 25.0
    max_restaurant_results: int = 50
    max_detour_calculations: int = 20
    cache_ttl_hours: int = 24

    cors_origins: str = "http://localhost:8081,http://localhost:19006,http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
