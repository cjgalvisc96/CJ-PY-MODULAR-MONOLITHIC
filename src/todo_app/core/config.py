"""Application settings (Pydantic BaseSettings), sourced from .env / environment."""

from functools import lru_cache
from typing import Any, Literal, Self
from urllib.parse import quote

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", hide_input_in_errors=True
    )

    owner: Literal["local", "dev", "prod"] = "local"  # the environment
    app_name: str = "todo-app"
    debug: bool = False
    log_level: str = "DEBUG"
    db_echo: bool = False

    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "todo"
    db_user: str = "todo"
    db_password: str = "changeme"
    db_pool_size: int = 10
    db_pool_max_overflow: int = 20

    cors_allow_origins: str = "*"
    cors_allow_credentials: bool = True
    cors_allow_methods: str = "*"
    cors_allow_headers: str = "*"

    cache_enable: bool = True
    cache_namespaces: str = "users,tasks,ai"
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: str = ""

    rate_limit_enabled: bool = True
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60

    # keycloak_url is how the API reaches Keycloak; keycloak_issuer overrides the expected
    # token issuer when clients use a different URL (empty = derived from url + realm).
    keycloak_url: str = "http://localhost:8080"
    keycloak_realm: str = "todo"
    keycloak_client_id: str = "todo-api"
    keycloak_issuer: str = ""

    aws_region: str = "us-east-1"
    bedrock_model_id: str = "anthropic.claude-3-5-sonnet-20240620-v1:0"

    # Telemetry is exported over OTLP; it needs a collector, so it is opt-in.
    observability_enable: bool = False
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"

    @model_validator(mode="after")
    def _refuse_the_development_password(self) -> Self:
        if self.owner != "local" and self.db_password.lower().startswith("changeme"):
            raise ValueError("DB_PASSWORD: set a real value, not the development default")
        return self

    @property
    def database_dsn(self) -> str:
        credentials = f"{quote(self.db_user, safe='')}:{quote(self.db_password, safe='')}"
        server = f"{credentials}@{self.db_host}:{self.db_port}"
        return f"postgresql+asyncpg://{server}/{self.db_name}"

    @property
    def redis_dsn(self) -> str:
        auth = f":{quote(self.redis_password, safe='')}@" if self.redis_password else ""
        return f"redis://{auth}{self.redis_host}:{self.redis_port}/{self.redis_db}"

    @property
    def keycloak_public_realm_url(self) -> str:
        """The realm URL as browsers and token issuers see it."""
        return (
            self.keycloak_issuer or f"{self.keycloak_url.rstrip('/')}/realms/{self.keycloak_realm}"
        )

    @property
    def cache_namespace_tuple(self) -> tuple[str, ...]:
        return tuple(n.strip() for n in self.cache_namespaces.split(",") if n.strip())

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_allow_origins.split(",") if o.strip()]

    def as_provider_dict(self) -> dict[str, Any]:
        """Flat dict fed into the DI Configuration provider, derived values included."""
        return self.model_dump() | {
            "database_dsn": self.database_dsn,
            "redis_dsn": self.redis_dsn,
            "cache_namespace_tuple": list(self.cache_namespace_tuple),
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
