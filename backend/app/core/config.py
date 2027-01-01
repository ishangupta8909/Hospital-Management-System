from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore"
    )

    app_env: str = "development"
    app_name: str = "Prinston Plainsboro Hospital HMS"
    cors_origins: str = "http://localhost:5173,http://localhost:8080,http://localhost"

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            o.strip()
            for o in self.cors_origins.split(",")
            if o.strip()
        ]


settings = Settings()