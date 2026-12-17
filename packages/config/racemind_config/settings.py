from typing import Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings

_DEV_DEFAULT_SECRET = "racemind-production-grade-hmac-sha256-secret-key-entropy-64bytes-min"
_DEV_DEFAULT_DB_PASS = "racemind_password"
_LOCAL_DB_HOSTS = {"", "localhost", "127.0.0.1", "::1", "db"}


def is_remote_db_host(hostname: Optional[str]) -> bool:
    """Return True when the target database host is outside local/Compose networks."""
    host = (hostname or "").strip().lower()
    if host in _LOCAL_DB_HOSTS or host.endswith(".internal"):
        return False
    return True


def normalize_postgres_url(raw_url: str, sslmode_override: Optional[str] = None) -> str:
    """
    Normalize a PostgreSQL connection URL for SQLAlchemy/psycopg2 and enforce SSL on remote hosts.
    Never include credentials in error messages.
    """
    url = raw_url.strip()
    if not url:
        raise ValueError("DATABASE_URL cannot be empty")

    if url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"):]

    parsed = urlsplit(url)
    if not parsed.scheme.startswith("postgresql"):
        raise ValueError("DATABASE_URL must use a postgresql:// scheme outside test mode")

    query_params = dict(parse_qsl(parsed.query, keep_blank_values=True))
    existing_ssl = query_params.get("sslmode", "").strip().lower()
    remote = is_remote_db_host(parsed.hostname)

    if remote:
        if existing_ssl in {"disable", "allow", "prefer"}:
            raise ValueError("Remote PostgreSQL connections require SSL (sslmode=require or stricter)")
        if not existing_ssl:
            target_ssl = (sslmode_override or "require").strip().lower()
            if target_ssl in {"disable", "allow", "prefer"}:
                raise ValueError("Remote PostgreSQL connections require SSL (sslmode=require or stricter)")
            query_params["sslmode"] = target_ssl
    elif sslmode_override and not existing_ssl:
        query_params["sslmode"] = sslmode_override.strip().lower()

    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urlencode(query_params), parsed.fragment))


class AppSettings(BaseSettings):
    """Centralized configuration for RaceMind applications."""

    # Database (supports either explicit DATABASE_URL/DIRECT_DATABASE_URL or discrete POSTGRES_* fields)
    DATABASE_URL: Optional[str] = Field(default=None, description="Full PostgreSQL DSN (e.g. Neon pooled URL)")
    DIRECT_DATABASE_URL: Optional[str] = Field(default=None, description="Direct non-pooled PostgreSQL DSN for Alembic")
    POSTGRES_USER: str = Field(default="racemind", description="Database user")
    POSTGRES_PASSWORD: str = Field(default="racemind_password", description="Database password")
    POSTGRES_HOST: str = Field(default="localhost", description="Database host")
    POSTGRES_PORT: int = Field(default=5432, description="Database port")
    POSTGRES_DB: str = Field(default="racemind_db", description="Database name")
    POSTGRES_SSLMODE: Optional[str] = Field(default=None, description="Optional sslmode (enforced 'require' for remote hosts)")

    # Conservative SQLAlchemy Pool Defaults (safe for single-worker free-tier PostgreSQL limits)
    DB_POOL_SIZE: int = Field(default=5, ge=1, le=50, description="SQLAlchemy base connection pool size")
    DB_MAX_OVERFLOW: int = Field(default=5, ge=0, le=50, description="SQLAlchemy overflow connection allowance")
    DB_POOL_TIMEOUT: int = Field(default=30, ge=1, le=120, description="Seconds to wait for pool checkout")
    DB_POOL_RECYCLE: int = Field(default=300, ge=30, le=3600, description="Seconds before recycling DB connections")

    # API Server
    API_PORT: int = Field(default=8000, description="Port for the API server")
    ENVIRONMENT: str = Field(default="development", description="Deployment environment (development, test, staging, production)")
    DEBUG: bool = Field(default=False, description="Enable debug endpoints/OpenAPI docs in non-dev environments")

    # Security & Rate Limiting
    SECRET_KEY: str = Field(
        default="racemind-production-grade-hmac-sha256-secret-key-entropy-64bytes-min",
        description="JWT Secret Key (must be at least 32 bytes for HMAC-SHA256)"
    )
    ALGORITHM: str = Field(default="HS256", description="JWT Algorithm")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, description="Token expiration in minutes")
    AUTH_RATE_LIMIT_LOGIN_REQUESTS: int = Field(default=10, ge=1, description="Max login attempts per window per IP")
    AUTH_RATE_LIMIT_REGISTER_REQUESTS: int = Field(default=5, ge=1, description="Max registration attempts per window per IP")
    AUTH_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, ge=1, description="Auth rate-limit window duration in seconds")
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
        if self.DATABASE_URL:
            return normalize_postgres_url(self.DATABASE_URL, self.POSTGRES_SSLMODE)
        raw = (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )
        return normalize_postgres_url(raw, self.POSTGRES_SSLMODE)

    @property
    def alembic_database_url(self) -> str:
        """Prefer non-pooled DIRECT_DATABASE_URL for schema migrations when provided."""
        if self.ENVIRONMENT == "test":
            return self.database_url
        if self.DIRECT_DATABASE_URL:
            return normalize_postgres_url(self.DIRECT_DATABASE_URL, self.POSTGRES_SSLMODE)
        return self.database_url

    @model_validator(mode="after")
    def validate_non_dev_secrets(self) -> "AppSettings":
        if self.ENVIRONMENT in {"staging", "production"}:
            if self.SECRET_KEY == _DEV_DEFAULT_SECRET or len(self.SECRET_KEY.encode("utf-8")) < 32:
                raise ValueError("SECRET_KEY must be overridden with a unique >=32-byte secret in staging/production")
            if self.DATABASE_URL:
                normalize_postgres_url(self.DATABASE_URL, self.POSTGRES_SSLMODE)
            else:
                if self.POSTGRES_PASSWORD == _DEV_DEFAULT_DB_PASS or not self.POSTGRES_PASSWORD:
                    raise ValueError("POSTGRES_PASSWORD must be overridden with a secure password in staging/production")
                normalize_postgres_url(
                    f"postgresql+psycopg2://u:p@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}",
                    self.POSTGRES_SSLMODE,
                )
            if self.DIRECT_DATABASE_URL:
                normalize_postgres_url(self.DIRECT_DATABASE_URL, self.POSTGRES_SSLMODE)
        return self

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = AppSettings()
