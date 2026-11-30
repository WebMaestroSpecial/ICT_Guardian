from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    supabase_jwt_secret: str = "development-only-secret"
    supabase_url: str = "http://127.0.0.1:15421"
    database_url: str = "postgresql://postgres:postgres@127.0.0.1:15432/postgres"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
