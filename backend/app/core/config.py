from __future__ import annotations

from pathlib import Path
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env",
        extra="ignore",
    )

    # Application configuration
    app_env: str = "development"
    app_name: str = "Prinston Plainsboro Hospital HMS"
    cookie_name: str = "hms_session"
    cookie_secure: bool = False
    cors_origins: str = (
        "http://localhost:5173,"
        "http://localhost:8080,"
        "http://localhost"
    )
    
    jwt_secret_key: str = "4887eec3fc0c0e10da6188a029e8bec891c42e7610d888635aae7eb9e6787c43"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 720
    initial_staff_password: str = "ChangeMe@2026!"

    # Database configuration
    db_host: str = "localhost"
    db_port: int = 1433
    db_name: str = "hms_db"
    db_user: str = "sa"
    sa_password: str

    db_driver: str = "ODBC Driver 18 for SQL Server"
    db_trust_server_certificate: str = "yes"
    
    # Clinic defaults
    clinic_name: str = "Prinston Plainsboro Hospital"
    clinic_address: str = "123 Health Avenue, Main Road"
    clinic_phone: str = "+91 98765 43210"
    clinic_email: str = "reception@prinstonplainsboro.example"
    clinic_reg_no: str = "REG/2026/001"

    clinic_id_prefix: str = "CLN"
    admission_id_prefix: str = "ADM"

    # Authentication rate limits
    login_rate_limit_max: int = 10
    login_rate_limit_window_sec: int = 300
    
    # Public admission rate limits
    public_admit_rate_limit_max: int = 20
    public_admit_rate_limit_window_sec: int = 300

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            o.strip()
            for o in self.cors_origins.split(",")
            if o.strip()
        ]

    @property
    def resolved_database_url(self) -> str:
        odbc = (
            f"DRIVER={{{self.db_driver}}};"
            f"SERVER={self.db_host},{self.db_port};"
            f"DATABASE={self.db_name};"
            f"UID={self.db_user};"
            f"PWD={self.sa_password};"
            f"TrustServerCertificate="
            f"{self.db_trust_server_certificate};"
            "Encrypt=yes;"
        )

        return (
            "mssql+pyodbc:///?odbc_connect="
            f"{quote_plus(odbc)}"
        )


settings = Settings()