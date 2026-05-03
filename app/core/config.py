from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Helix AI Support Concierge"
    database_url: str = "sqlite+aiosqlite:///./helix_srop.db"
    chroma_path: str = "./.chroma"
    chroma_collection: str = "helix_docs"
    llm_model: str = "gemini-2.0-flash"
    llm_timeout_seconds: float = 20.0
    google_api_key: str = ""
    embedding_model: str = "models/text-embedding-004"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()