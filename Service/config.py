import os
from dataclasses import dataclass

try:
    from local_config import LOCAL_SETTINGS
except ImportError:
    LOCAL_SETTINGS = {}


def read_csv_setting(name: str, default_value: str) -> tuple[str, ...]:
    raw_value = os.getenv(name, str(LOCAL_SETTINGS.get(name, default_value)))
    return tuple(
        item.strip()
        for item in raw_value.split(",")
        if item.strip()
    )


def read_setting(name: str, default_value: str) -> str:
    return os.getenv(name, str(LOCAL_SETTINGS.get(name, default_value)))


@dataclass(frozen=True)
class Settings:
    # Keep deploy-time settings outside main.py so the API code stays focused.
    mysql_host: str = read_setting("MYSQL_HOST", "localhost")
    mysql_port: int = int(read_setting("MYSQL_PORT", "3306"))
    mysql_user: str = read_setting("MYSQL_USER", "soil_user")
    mysql_password: str = read_setting("MYSQL_PASSWORD", "")
    mysql_database: str = read_setting("MYSQL_DATABASE", "soilmoisture")
    cors_origins: tuple[str, ...] = read_csv_setting(
        "CORS_ORIGINS",
        "*",
    )
    cors_methods: tuple[str, ...] = read_csv_setting("CORS_METHODS", "*")
    cors_headers: tuple[str, ...] = read_csv_setting("CORS_HEADERS", "*")
    admin_username: str = read_setting("ADMIN_USERNAME", "admin")
    admin_password: str = read_setting("ADMIN_PASSWORD", "")
    admin_token: str = read_setting("ADMIN_TOKEN", "")
    camera_capture_interval_seconds: int = int(read_setting("CAMERA_CAPTURE_INTERVAL_SECONDS", "600"))


settings = Settings()
