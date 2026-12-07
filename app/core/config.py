from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Notre Cuisine"
    environment: str = "development"
    database_url: str = "sqlite:///./notre_cuisine.db"
    default_household_name: str = "Notre Cuisine"
    default_language: str = "fr"

    openai_api_key: str | None = None
    openai_model: str = "gpt-5-mini"

    whatsapp_access_token: str | None = None
    whatsapp_phone_number_id: str | None = None
    whatsapp_verify_token: str = "change-me"
    whatsapp_app_secret: str | None = None
    whatsapp_api_version: str = "v23.0"
    allowed_whatsapp_numbers: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def allowed_numbers(self) -> set[str]:
        return {item.strip().replace("+", "") for item in self.allowed_whatsapp_numbers.split(",") if item.strip()}


settings = Settings()
