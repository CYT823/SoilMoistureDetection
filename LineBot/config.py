import os
from dataclasses import dataclass

try:
    from local_config import LOCAL_SETTINGS
except ImportError:
    LOCAL_SETTINGS = {}


def read_setting(name: str, default_value: str) -> str:
    return os.getenv(name, str(LOCAL_SETTINGS.get(name, default_value)))


@dataclass(frozen=True)
class Settings:
    line_channel_secret: str = read_setting("LINE_CHANNEL_SECRET", "")
    line_channel_access_token: str = read_setting("LINE_CHANNEL_ACCESS_TOKEN", "")
    line_bot_base_url: str = read_setting("LINE_BOT_BASE_URL", "").rstrip("/")
    soil_api_base_url: str = read_setting("SOIL_API_BASE_URL", "https://soilservice.zeabur.app").rstrip("/")
    soil_api_admin_token: str = read_setting(
        "SOIL_API_ADMIN_TOKEN",
        read_setting("ADMIN_TOKEN", ""),
    )


settings = Settings()
