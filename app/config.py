from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    anthropic_api_key: str = ""
    heygen_api_key: str = ""
    heygen_avatar_id: str = "4b971c2cd83349fdb3550732c58533a3"
    heygen_voice_id: Optional[str] = None

    youtube_client_id: str = ""
    youtube_client_secret: str = ""
    youtube_token_file: str = "youtube_token.json"

    tiktok_client_key: str = ""
    tiktok_client_secret: str = ""
    tiktok_access_token: str = ""

    meta_app_id: str = ""
    meta_app_secret: str = ""
    meta_access_token: str = ""
    facebook_page_id: str = ""
    instagram_account_id: str = ""

    app_host: str = "0.0.0.0"
    app_port: int = 8000
    db_path: str = "cowboy_creator.db"

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
