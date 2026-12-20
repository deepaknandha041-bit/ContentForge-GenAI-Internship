"""Configuration and environment variable management for ContentForge."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE_PATH = BASE_DIR / ".env"

# Load variables from ContentForge/.env when the module is imported.
load_dotenv(dotenv_path=ENV_FILE_PATH)

DEFAULT_PROVIDER = "gemini"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"

# Mapping of provider names to their expected environment variable names.
# This makes it straightforward to integrate Groq or other providers later.
PROVIDER_ENV_VARS: dict[str, str] = {
    "gemini": "GEMINI_API_KEY",
    "groq": "GROQ_API_KEY",
}

SUPPORTED_TONES: tuple[str, ...] = (
    "casual",
    "professional",
    "friendly",
    "funny",
    "motivational",
)
SUPPORTED_PLATFORMS: tuple[str, ...] = ("general", "instagram", "linkedin", "facebook")
SUPPORTED_LENGTHS: tuple[str, ...] = ("short", "medium", "long")

_PLACEHOLDER_VALUES: frozenset[str] = frozenset(
    {
        "your_gemini_api_key_here",
        "your_api_key_here",
        "replace_with_your_api_key",
    }
)


class ConfigurationError(Exception):
    """Raised when required configuration or API credentials are missing or invalid."""


def reload_environment() -> None:
    """Reload environment variables from the project .env file."""
    load_dotenv(dotenv_path=ENV_FILE_PATH, override=False)


def get_api_key(provider: str = DEFAULT_PROVIDER) -> str:
    """Return the validated API key for the requested LLM provider.

    Args:
        provider: Name of the LLM provider (e.g., "gemini").

    Returns:
        The non-empty API key string.

    Raises:
        ConfigurationError: If the provider is unknown, the variable is missing,
            or the value is still an unchanged placeholder.
    """
    normalized_provider = provider.strip().lower()
    env_var = PROVIDER_ENV_VARS.get(normalized_provider)
    if not env_var:
        supported = ", ".join(sorted(PROVIDER_ENV_VARS))
        raise ConfigurationError(
            f"Unsupported provider '{provider}'. Supported providers: {supported}."
        )

    reload_environment()
    api_key = os.getenv(env_var, "").strip()

    if not api_key:
        raise ConfigurationError(
            f"{env_var} is missing. Add it to your .env file before running ContentForge."
        )

    if api_key.lower() in _PLACEHOLDER_VALUES:
        raise ConfigurationError(
            f"{env_var} in .env is still set to the example placeholder. "
            "Replace it with your real API key from Google AI Studio."
        )

    return api_key


def get_model_name(provider: str = DEFAULT_PROVIDER) -> str:
    """Return the configured model name for the given provider."""
    normalized_provider = provider.strip().lower()
    if normalized_provider == "gemini":
        configured = os.getenv("GEMINI_MODEL", "").strip()
        return configured or DEFAULT_GEMINI_MODEL

    raise ConfigurationError(
        f"No default model configured for provider '{provider}'."
    )
