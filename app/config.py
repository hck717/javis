from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    assistant_name: str = "Javis"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"
    database_url: str = "postgresql+psycopg://jarvis:jarvis@localhost:5432/jarvis"
    default_language: str = "auto"


settings = Settings()
