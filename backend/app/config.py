from pydantic_settings import BaseSettings
from typing import List, Optional


class Settings(BaseSettings):
    # Server
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    backend_reload: bool = False

    # OpenAI (for ADK LiteLLM wrapper)
    openai_api_key: str
    openai_model: str = "gpt-4"
    openai_temperature: float = 0.7

    # Google ADK Configuration
    adk_enabled: bool = True
    adk_agent_timeout: int = 300  # seconds
    adk_max_retries: int = 3

    # Security
    secret_key: str
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24

    # Rate Limiting
    rate_limit_per_minute: int = 60

    # CORS
    cors_origins: str = "http://localhost:3000,http://localhost:5173"
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    # PDF Service
    pdf_service: str = "weasyprint"

    # Cache Configuration
    cache_ttl_days: int = 7  # Time to live for cached syllabus data
    cache_max_size: int = 1000  # Maximum number of items in memory cache
    cache_storage_type: str = "file"  # "file" or "memory"

    # Upload Configuration
    upload_dir: str = "backend/app/storage/uploads"
    max_upload_size_mb: int = 10  # Maximum file upload size in MB

    # Web Search Configuration
    web_search_enabled: bool = True
    web_search_max_results: int = 5  # Maximum search results to retrieve
    
    # Browserbase MCP (web search provider)
    browserbase_mcp_url: Optional[str] = None
    browserbase_api_key: Optional[str] = None
    browserbase_project_id: Optional[str] = None
    browserbase_model_api_key: Optional[str] = None
    browserbase_use_remote: bool = True
    browserbase_timeout_seconds: int = 180  # Seconds to wait on MCP responses

    # Logging
    log_level: str = "INFO"

    # Frontend (optional env passthrough)
    vite_api_url: Optional[str] = None

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

