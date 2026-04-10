from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    app_name: str = 'FinOps Investigator'
    secret_key: str = 'change_me'
    access_token_expire_minutes: int = 720
    cors_origins: str = 'http://localhost:5176,http://localhost:5173,http://127.0.0.1:5176,http://127.0.0.1:5173'

    database_url: str = 'postgresql+psycopg2://finops:finops@db:5432/finops'

    # thresholds
    stopped_days_threshold: int = 7
    growth_threshold_percent: float = 20.0


settings = Settings()
