import pytest
from pydantic import ValidationError

from dharana.config import Settings


@pytest.fixture
def services(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DHARANA_POSTGRES_URL", "postgresql://dev:example@localhost/db")
    monkeypatch.setenv("DHARANA_REDIS_URL", "redis://localhost:6379")
    monkeypatch.setenv("DHARANA_FALKORDB_URL", "redis://localhost:6380")


def test_service_endpoints(services: None) -> None:
    settings = Settings()
    assert settings.postgres_url.path == "/db"
    assert settings.redis_url.port == 6379
    assert settings.falkordb_url.port == 6380
    assert "example" not in repr(settings)


@pytest.mark.parametrize("name", ["POSTGRES", "REDIS", "FALKORDB"])
def test_missing_url(
    services: None, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    monkeypatch.delenv(f"DHARANA_{name}_URL")
    with pytest.raises(ValidationError, match="Field required"):
        Settings()


@pytest.mark.parametrize("name", ["POSTGRES", "REDIS", "FALKORDB"])
def test_invalid_url(
    services: None, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    monkeypatch.setenv(f"DHARANA_{name}_URL", "https://dev:example@localhost")
    with pytest.raises(ValidationError) as error:
        Settings()
    assert "example" not in str(error.value)
