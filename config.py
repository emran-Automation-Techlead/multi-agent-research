from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openai_api_key: str
    anthropic_api_key: str
    openai_research_model: str = "gpt-4o-mini"
    openai_critic_model: str = "gpt-4o"
    claude_model: str = "claude-sonnet-4-6"
    max_concurrent_agents: int = 5
    scrape_timeout_seconds: int = 10
    max_content_chars: int = 3000

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
