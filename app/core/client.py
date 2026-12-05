from functools import lru_cache

from groq import Groq

from app.core.config import get_settings


class ConfigurationError(RuntimeError):
    """Raised when required application configuration is missing."""


_PLACEHOLDER_KEYS = {"", "YOUR_GROQ_API_KEY"}


@lru_cache(maxsize=1)
def get_client() -> Groq:
    """Lazily initialize and return the shared Groq client."""
    settings = get_settings()
    if not settings.groq_api_key or settings.groq_api_key in _PLACEHOLDER_KEYS:
        raise ConfigurationError(
            "Groq API key not found. Set GROQ_API_KEY (or groq_api_key) in .env or the environment."
        )
    return Groq(api_key=settings.groq_api_key)


def get_model() -> str:
    """Return the configured Groq model identifier."""
    return get_settings().groq_model
