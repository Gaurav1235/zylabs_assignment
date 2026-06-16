from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # LLM configuration (provider-agnostic via langchain init_chat_model)
    llm_provider: str = "anthropic"
    model_name: str = "claude-sonnet-4-6"
    anthropic_api_key: str | None = None
    openai_api_key: str | None = None

    # Research tooling
    tavily_api_key: str | None = None

    # Persistence
    database_url: str = "sqlite:///./data/app.db"
    checkpoint_db_path: str = "./data/checkpoints.sqlite"

    # Workflow
    max_iterations: int = 2
    max_tokens: int = 8000

    # API
    cors_origins: str = "http://localhost:3000,http://localhost:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
