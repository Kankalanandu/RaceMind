from pydantic_settings import BaseSettings
from pydantic import Field

class AppSettings(BaseSettings):
    """Centralized configuration for RaceMind applications."""
    # Database
    POSTGRES_USER: str = Field(default="racemind", description="Database user")
    POSTGRES_PASSWORD: str = Field(default="racemind_password", description="Database password")
    POSTGRES_HOST: str = Field(default="localhost", description="Database host")
    POSTGRES_PORT: int = Field(default=5432, description="Database port")
    POSTGRES_DB: str = Field(default="racemind_db", description="Database name")

    # API Server
    API_PORT: int = Field(default=8000, description="Port for the API server")
    ENVIRONMENT: str = Field(default="development", description="Deployment environment")

    # Security
    SECRET_KEY: str = Field(
        default="racemind-production-grade-hmac-sha256-secret-key-entropy-64bytes-min",
        description="JWT Secret Key (must be at least 32 bytes for HMAC-SHA256)"
    )
    ALGORITHM: str = Field(default="HS256", description="JWT Algorithm")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, description="Token expiration in minutes")
    CORS_ORIGINS: list[str] = Field(
        default=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173", "http://127.0.0.1:3000"],
        description="Allowed CORS origins"
    )

    @property
    def database_url(self) -> str:
        if self.ENVIRONMENT == "test":
            return "sqlite:///./test_racemind.db"
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore"
    }

settings = AppSettings()
