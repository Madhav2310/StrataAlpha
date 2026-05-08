"""Application configuration loaded from environment variables."""



from functools import lru_cache

from pathlib import Path



from pydantic_settings import BaseSettings, SettingsConfigDict





class Settings(BaseSettings):

    """Central configuration for StrataAlpha."""



    model_config = SettingsConfigDict(

        env_file=str(Path(__file__).resolve().parents[3] / ".env"),

        env_file_encoding="utf-8",

        extra="ignore",

    )



    # App

    app_name: str = "strataalpha"

    app_env: str = "development"

    debug: bool = True

    log_level: str = "INFO"



    # Auth

    auth_bypass: bool = True

    dev_user_id: str = "madhmitt"



    # GenAI API

    genai_hostname: str = "https://genai-api.visa.com"

    genai_username: str = ""

    genai_password: str = ""

    genai_application_name: str = ""

    genai_end_user: str = ""

    model_service_base_url: str = "https://genai-api.visa.com"



    # SSL

    ssl_cert_file: str = ""

    requests_ca_bundle: str = ""



    # LLM Keys

    openai_api_key: str = ""

    anthropic_api_key: str = ""

    gemini_api_key: str = ""



    # Models

    frontier_model: str = "gpt-5.4-mini"

    embedding_model: str = "text-embedding-3-small"

    vision_model: str = "gemini-3-flash-preview"



    # Database

    postgres_host: str = "localhost"

    postgres_port: int = 5432

    postgres_user: str = "strataalpha_user"

    postgres_password: str = "strataalpha_dev_password"

    postgres_database: str = "strataalpha"

    postgres_schema: str = "public"

    database_url: str = "postgresql+psycopg://strataalpha_user:strataalpha_dev_password@localhost:5432/strataalpha"



    # LangSmith

    langsmith_tracing: bool = True

    langsmith_api_key: str = ""

    langsmith_endpoint: str = ""

    langsmith_project: str = "strataalpha-dev"



    # Redis

    redis_url: str = "redis://localhost:6379/0"



    # Object Store

    object_store_type: str = "local"

    object_store_path: str = "./data/blobs"



    # Server

    api_host: str = "0.0.0.0"

    api_port: int = 8000



    # Worker

    worker_concurrency: int = 4

    worker_queue_prefix: str = "strataalpha"



    @property

    def async_database_url(self) -> str:

        """Async database URL for SQLAlchemy async sessions."""

        return self.database_url.replace("postgresql+psycopg", "postgresql+psycopg")





@lru_cache

def get_settings() -> Settings:

    """Cached settings singleton."""

    return Settings()


