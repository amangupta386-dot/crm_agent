from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AI Mini CRM"
    database_url: str = "sqlite:///./crm.db"
    secret_key: str = "crm-dev-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480
    # OpenAI-compatible API — defaults to Groq
    llm_api_key: str = ""
    groq_api_key: str = ""  # alias: if set, used when llm_api_key is empty
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = "llama-3.3-70b-versatile"
    cors_origins: str = "http://localhost:3000,http://localhost:5173,http://localhost,http://frontend:80"

    @property
    def effective_llm_api_key(self) -> str:
        return (self.llm_api_key or self.groq_api_key or "").strip()

    @property
    def effective_llm_model(self) -> str:
        # Accept "groq:llama-3.3-70b-versatile" or bare model id
        model = (self.llm_model or "").strip()
        if model.lower().startswith("groq:"):
            model = model.split(":", 1)[1].strip()
        return model or "llama-3.3-70b-versatile"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
