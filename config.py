from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # DeepSeek
    deepseek_api_key: str
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    # Supabase
    supabase_url: str
    supabase_service_key: str
    supabase_storage_bucket: str = "sanya-templates"

    # Google Cloud Vision
    google_application_credentials: str = ""

    # App
    app_env: str = "development"

    class Config:
        env_file = ".env"


settings = Settings()
