import pytest

from dharana.dlp.redactor import redact


def fake_pem(label: str) -> str:
    return f"-----BEGIN {label}-----\nfake\n-----END {label}-----"


# Synthetic placeholders only. gitleaks:allow
@pytest.mark.parametrize(
    "token",
    [
        "AKIA" + "X" * 16,
        "ASIA" + "Y" * 16,
        "ghp_" + "x" * 36,
        "gho_" + "x" * 36,
        "github_pat_" + "X_1" * 27,
        "sk-" + "x" * 40,
        "sk-ant-" + "x" * 50,
        "AIza" + "x" * 35,
        "Bearer fake-value",
        "eyJfake.fake.fake",
        pytest.param(
            fake_pem("RSA PRIVATE KEY"),
            id="fake-pem",
        ),
    ],
)
def test_inline(token: str) -> None:
    masked, count = redact(f"before {token} after")
    assert count == 1
    assert masked.startswith("before [REDACTED:")
    assert masked.endswith("] after")
    assert token not in masked
    assert redact(masked) == (masked, 0)


@pytest.mark.parametrize(
    "text",
    [
        'export DB_PASSWORD="fake value"',
        "AWS_SECRET_ACCESS_KEY=fake",
        "secret = fake",
        "api_key: fake",
        "Token='fake'",
        '{"accessToken": "fake"}',
        "Authorization: Bearer fake",
        "signing_key: fake1234567890ABCDEF",
        pytest.param("PRIVATE_KEY=" + fake_pem("PRIVATE KEY"), id="assigned-pem"),
        pytest.param(
            fake_pem("OPENSSH PRIVATE KEY").split("-----END")[0], id="partial-pem"
        ),
    ],
)
def test_credentials(text: str) -> None:
    masked, count = redact(text)
    assert "fake" not in masked
    assert count == 1
    assert redact(masked) == (masked, 0)


def test_count_and_context() -> None:
    masked, count = redact("password=fake\nTOKEN=fake\nkeep this")
    assert count == 2
    assert masked.endswith("\nkeep this")
    assert "fake" not in masked


def test_safe_text() -> None:
    text = "token budget, git commit abcdef1234567890, signing_key=demo"
    assert redact(text) == (text, 0)


@pytest.mark.parametrize(
    "text",
    [
        "TOKEN=first&fake",
        "PASSWORD=one;fake",
        "Authorization: Basic fake",
        "secret_key=fake",
        "password='abc fake",
        "password=fake,one TOKEN=fake",
        "password=abc&fake",
    ],
)
def test_credential_remainders(text: str) -> None:
    assert "fake" not in redact(text)[0]


def test_nested_assignment() -> None:
    masked, count = redact('key="TOKEN=fake"')
    assert "fake" not in masked
    assert count == 1
    assert redact(masked) == (masked, 0)
