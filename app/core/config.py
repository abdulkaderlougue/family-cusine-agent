from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Notre Cuisine"
    environment: str = "development"
    database_url: str = "sqlite:///./notre_cuisine.db"
    default_household_name: str = "Notre Cuisine"
    default_language: str = "fr"

    # Anthropic
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-haiku-5-5"
    anthropic_max_tokens: int = 1024

    # WhatsApp Agent API (not Meta WhatsApp Cloud API)
    whatsapp_access_token: str 
    whatsapp_user_id: int 
    whatsapp_agent_base_url: str = "https://api.whatsapp.com/agent/v1/"
    whatsapp_agent_polling_enabled: bool = False
    whatsapp_agent_limit: int = 10
    whatsapp_agent_timeout: int = 25
    whatsapp_agent_initial_offset: int | None = None
    whatsapp_agent_offset_file: str = ".whatsapp_agent_offset"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
