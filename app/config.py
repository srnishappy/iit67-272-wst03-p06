from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://p06_user:p06_dev_secret_2026@localhost:5432/patient_disease_db"
    app_title: str = "Patient & Disease Management API (P06)"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
