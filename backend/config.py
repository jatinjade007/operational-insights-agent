from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    openai_classifier_model: str = "gpt-4o-mini"
    max_upload_size_mb: int = 50
    max_dataframe_rows: int = 100_000
    session_ttl_seconds: int = 3600
    log_level: str = "INFO"
    cors_origins: List[str] = ["http://localhost:5173"]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
