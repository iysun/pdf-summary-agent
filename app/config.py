from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str = ""
    openai_base_url: str | None = None
    openai_model: str = "gpt-4o-mini"
    database_url: str = "sqlite+aiosqlite:///./data/pdf_agent.db"
    upload_dir: str = "./data/uploads"
    max_pdf_chars: int = 80_000


settings = Settings()
