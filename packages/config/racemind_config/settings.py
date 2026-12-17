from pydantic import Field, model_validator
from pydantic_settings import BaseSettings


_DEV_DEFAULT_SECRET = "racemind-production-grade-hmac-sha256-secret-key-entropy-64bytes-min"
_DEV_DEFAULT_DB_PASS = "racemind_password"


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
    ENVIRONMENT: str = Field(default="development", description="Deployment environment (development, test, staging, production)")
    DEBUG: bool = Field(default=False, description="Enable debug endpoints/OpenAPI docs in non-dev environments")

    # Security
    SECRET_KEY: str = Field(
        default="racemind-production-grade-hmac-sha256-secret-key-entropy-64bytes-min",
        description="JWT Secret Key (must be at least 32 bytes for HMAC-SHA256)"
    )
    ALGORITHM: str = Field(default="HS256", description="JWT Algorithm")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, description="Token expiration in minutes")
    CORS_ORIGINS: list[str] = Field(
        default=[
            "http://localhost:5173",
            "http://localhost:3000",
            "http://localhost:8080",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:8080",
        ],
        description="Allowed CORS origins",
    )
    TRUSTED_HOSTS: list[str] = Field(
        default=["*"],
        description="Allowed Host headers for TrustedHostMiddleware",
    )

    @property
    def database_url(self) -> str:
        if self.ENVIRONMENT == "test":
            return "sqlite:///./test_racemind.db"
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @model_validator(mode="after")
    def validate_non_dev_secrets(self) -> "AppSettings":
        if self.ENVIRONMENT in {"staging", "production"}:
            if self.SECRET_KEY == _DEV_DEFAULT_SECRET or len(self.SECRET_KEY.encode("utf-8")) < 32:
                raise ValueError("SECRET_KEY must be overridden with a unique >=32-byte secret in staging/production")
            if self.POSTGRES_PASSWORD == _DEV_DEFAULT_DB_PASS or not self.POSTGRES_PASSWORD:
                raise ValueError("POSTGRES_PASSWORD must be overridden with a secure password in staging/production")
        return self

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = AppSettings()
