import pytest
from pydantic import ValidationError

from adk_pit_window.settings import Settings


@pytest.fixture(autouse=True)
def gemini_api_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GOOGLE_GENAI_USE_ENTERPRISE", raising=False)
    monkeypatch.delenv("PIT_WINDOW_MODEL", raising=False)


def load() -> Settings:
    return Settings(_env_file=None)  # pyright: ignore[reportCallIssue]


def test_model_is_configurable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GOOGLE_API_KEY", "key")
    monkeypatch.setenv("PIT_WINDOW_MODEL", "gemini-pro-latest")

    assert load().agent_model == "gemini-pro-latest"


def test_empty_api_key_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GOOGLE_API_KEY", "")

    with pytest.raises(ValidationError, match="GOOGLE_API_KEY"):
        load()
