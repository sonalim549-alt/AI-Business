from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Business Growth Platform — Capture. Score. Follow up. Grow."
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    api_base_url: str = "http://127.0.0.1:8000/api/v1"

    database_url: str = "sqlite:///./growth_ai.db"

    llm_provider: str = "gemini"  # gemini | openai | mock
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    default_currency: str = "INR"
    default_timezone: str = "Asia/Kolkata"

    # Follow-up Sending & Scheduler
    demo_send_mode: bool = True
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""

    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_whatsapp_from: str = "whatsapp:+14155238886"

    # Optional Production Security (leave empty for frictionless hackathon demos)
    app_admin_password: str = ""
    rate_limit_per_minute: int = 240

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
