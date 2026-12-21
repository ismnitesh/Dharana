"""Service endpoints validated at startup."""

from urllib.parse import urlsplit

from pydantic import Field, PostgresDsn, RedisDsn, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Read service URLs from the environment or an explicitly supplied env file."""

    model_config = SettingsConfigDict(
        env_prefix="DHARANA_", hide_input_in_errors=True, extra="ignore"
    )

    postgres_url: PostgresDsn = Field(repr=False)
    redis_url: RedisDsn = Field(repr=False)
    falkordb_url: RedisDsn = Field(repr=False)


class GatewaySettings(Settings):
    """Only the gateway needs identity-provider configuration."""

    search_api_key: SecretStr | None = None
    issuer: str
    jwks_url: str

    @field_validator("issuer", "jwks_url")
    @classmethod
    def require_https(cls, value: str) -> str:
        url = urlsplit(value)
        if (
            url.scheme != "https"
            or not url.hostname
            or url.username is not None
            or url.fragment
            or url.query
            or any(c.isspace() for c in value)
        ):
            raise ValueError("Expected an absolute HTTPS URL without credentials")
        return value


class WorkerSettings(Settings):
    """Bound independent project ingestions in each worker process."""

    semaphore_limit: int = Field(default=4, ge=1, le=32)
