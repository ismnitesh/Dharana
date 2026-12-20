"""Service endpoints validated at startup."""

from pydantic import Field, PostgresDsn, RedisDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Read service URLs from the environment or an explicitly supplied env file."""

    model_config = SettingsConfigDict(
        env_prefix="DHARANA_", hide_input_in_errors=True, extra="ignore"
    )

    postgres_url: PostgresDsn = Field(repr=False)
    redis_url: RedisDsn = Field(repr=False)
    falkordb_url: RedisDsn = Field(repr=False)
