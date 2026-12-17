from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    google_api_key: str = ""
    groq_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    groq_model: str = "openai/gpt-oss-120b"
    admin_url: str = "mysql+pymysql://admin:adminpw@localhost:3306/supply"    # seeding only
    readonly_url: str = "mysql+pymysql://reader:readpw@localhost:3306/supply"  # the app uses this
    history_db: str = "history.db"
    max_rows: int = 200
    query_timeout_ms: int = 5000
    rate_limit_per_minute: int = 20

settings = Settings()
