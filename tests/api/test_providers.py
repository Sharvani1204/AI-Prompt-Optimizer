from unittest.mock import patch
from backend.providers import get_provider


def test_provider_factory_routing():
    assert get_provider("gpt-4o").provider_name == "openai"
    assert get_provider("gemini-1.5-pro").provider_name == "gemini"
    assert get_provider("claude-sonnet-4-20250514").provider_name == "anthropic"
    assert get_provider("openai/gpt-oss-20b").provider_name == "groq"


def test_unconfigured_provider_returns_error_not_simulation():
    with patch.dict("os.environ", {}, clear=True):
        provider = get_provider("gemini-1.5-pro", api_key="")
        res = provider.generate("Hello", "gemini-1.5-pro")
    assert res.is_simulated is False
    assert res.error is not None
    assert "GEMINI_API_KEY" in res.error


def test_provider_failure_does_not_silently_simulate():
    provider = get_provider("gemini-1.5-pro", api_key="fake-key")
    with patch("requests.post", side_effect=TimeoutError("Connection timed out")):
        res = provider.generate("Hello", "gemini-1.5-pro")
    assert res.is_simulated is False
    assert res.text == ""
    assert "timed out" in (res.error or "").lower()
