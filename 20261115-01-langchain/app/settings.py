from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    VECTOR_STORE_PATH: str = "/app/vector_store/index.faiss"
    GOOGLE_API_KEY: str
    OLLAMA_API_KEY: str
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()

__all__ = ["settings"]