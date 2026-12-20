"""LLM content generation engine for ContentForge (Week 1 + Week 2)."""

from __future__ import annotations

from typing import Callable

from google import genai
from google.genai import errors, types

import prompts
from config import (
    ConfigurationError,
    DEFAULT_PROVIDER,
    SUPPORTED_LENGTHS,
    SUPPORTED_PLATFORMS,
    SUPPORTED_TONES,
    get_api_key,
    get_model_name,
)

TONE_GUIDELINES: dict[str, str] = {
    "casual": "Friendly, warm, conversational, and relatable for everyday readers.",
    "professional": "Polished, insightful, credible, and tailored for industry peers.",
    "friendly": "Warm, approachable, conversational, and relatable for everyday readers.",
    "funny": "Clever, playful, and witty with tasteful humor that still stays on topic.",
    "motivational": "Inspiring, uplifting, action-oriented, and encouraging.",
}

PLATFORM_GUIDELINES: dict[str, str] = {
    "general": "Versatile style suitable across major social media platforms.",
    "instagram": "Engaging opening hook, conversational flow, and visual storytelling.",
    "linkedin": "Value-driven insight, clear takeaway, and professional discussion prompt.",
    "facebook": "Approachable, shareable, and community discussion friendly.",
}

LENGTH_GUIDELINES: dict[str, str] = {
    "short": "Concise and punchy (1 to 2 sentences per caption).",
    "medium": "Balanced length (2 to 3 sentences per caption).",
    "long": "Detailed and story-driven (3 to 5 sentences per caption).",
}

_WEEK1_SYSTEM_INSTRUCTION = (
    "You are an expert social media copywriter. Always follow the requested "
    "tone, platform style, length, and output format precisely. Never include "
    "preambles, disclaimers, or extra commentary outside the three captions."
)


class CaptionGenerationError(Exception):
    """Raised when content generation fails due to config, network, or API issues."""


def _validate_choice(value: str, allowed: tuple[str, ...], label: str) -> str:
    """Normalize and validate a string option against an allowed tuple."""
    if not isinstance(value, str):
        raise ValueError(f"{label} must be a text value.")
    normalized = value.strip().lower()
    if normalized not in allowed:
        options = ", ".join(allowed)
        raise ValueError(f"Unsupported {label.lower()} '{value}'. Choose from: {options}.")
    return normalized


def build_caption_prompt(
    topic: str,
    tone: str = "casual",
    platform: str = "general",
    length: str = "medium",
    include_hashtags: bool = True,
) -> str:
    """Build a structured Week 1 prompt instructing the LLM to return 3 unique captions."""
    hashtag_rule = (
        "Include 3 to 5 relevant hashtags at the end of each caption."
        if include_hashtags
        else "Do not include any hashtags."
    )

    return (
        f'Generate exactly 3 unique, non-repetitive social media captions about: "{topic}".\n\n'
        "Requirements:\n"
        f"- Tone ({tone.capitalize()}): {TONE_GUIDELINES[tone]}\n"
        f"- Platform ({platform.capitalize()}): {PLATFORM_GUIDELINES[platform]}\n"
        f"- Length ({length.capitalize()}): {LENGTH_GUIDELINES[length]}\n"
        f"- Hashtags: {hashtag_rule}\n"
        "- Give each caption a noticeably different angle (for example: an engaging hook "
        "or question, a practical insight, and a forward-looking call-to-action).\n"
        "- Return ONLY the three captions using this exact format:\n\n"
        "Caption 1:\n"
        "<caption 1 text>\n\n"
        "Caption 2:\n"
        "<caption 2 text>\n\n"
        "Caption 3:\n"
        "<caption 3 text>"
    )


def _classify_client_error(exc: errors.ClientError, model: str) -> str:
    """Map Google GenAI ClientError codes/messages to safe, user-friendly text."""
    code = getattr(exc, "code", None)
    message = (getattr(exc, "message", "") or str(exc)).lower()

    if (
        code in (401, 403)
        or "api key" in message
        or "api_key_invalid" in message
        or "permission" in message
        or "unauthenticated" in message
    ):
        return (
            "Authentication failed: Your Gemini API key is invalid or unauthorized. "
            "Please verify GEMINI_API_KEY in your .env file."
        )

    if code == 429 or "quota" in message or "resource_exhausted" in message or "rate limit" in message:
        return (
            "Quota or rate limit reached for the Gemini API. "
            "Please wait a moment and try again."
        )

    if code == 404 or "not found" in message:
        return (
            f"The configured Gemini model '{model}' was not found or is unavailable. "
            "Check GEMINI_MODEL in your settings."
        )

    return f"Gemini API rejected the request (status {code or 'unknown'}). Please try again."


def _generate_with_gemini(
    prompt: str,
    api_key: str,
    model: str,
    system_instruction: str = prompts.SYSTEM_PROMPT,
    temperature: float = 0.8,
) -> str:
    """Send a prompt to Google Gemini using the official google-genai SDK."""
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=temperature,
                system_instruction=system_instruction,
            ),
        )
    except errors.ClientError as exc:
        raise CaptionGenerationError(_classify_client_error(exc, model)) from exc
    except errors.ServerError as exc:
        raise CaptionGenerationError(
            "Gemini servers encountered a temporary issue. Please try again in a few moments."
        ) from exc
    except errors.APIError as exc:
        raise CaptionGenerationError(
            "An unexpected Gemini API error occurred while generating content."
        ) from exc
    except (OSError, ConnectionError, TimeoutError) as exc:
        raise CaptionGenerationError(
            "Network error: Unable to reach the Gemini API. Check your internet connection."
        ) from exc
    except Exception as exc:
        exc_name = type(exc).__name__.lower()
        if any(term in exc_name for term in ("connect", "timeout", "network", "transport", "ssl", "request")):
            raise CaptionGenerationError(
                "Network error: Unable to reach the Gemini API. Check your internet connection."
            ) from exc
        raise CaptionGenerationError(
            f"Unexpected error while communicating with Gemini ({type(exc).__name__})."
        ) from exc

    text = (getattr(response, "text", None) or "").strip()
    if not text:
        raise CaptionGenerationError(
            "Gemini returned an empty response. Please try a different topic or try again."
        )
    return text


ProviderHandler = Callable[[str, str, str, str, float], str]

# Provider registry for modular multi-LLM support (e.g., adding Groq later).
_PROVIDER_HANDLERS: dict[str, ProviderHandler] = {
    "gemini": _generate_with_gemini,
}


def run_prompt(
    prompt: str,
    provider: str = DEFAULT_PROVIDER,
    system_instruction: str = prompts.SYSTEM_PROMPT,
    temperature: float = 0.8,
) -> str:
    """Resolve provider config, validate credentials, and run a prompt against the LLM."""
    normalized_provider = provider.strip().lower()
    handler = _PROVIDER_HANDLERS.get(normalized_provider)
    if handler is None:
        available = ", ".join(sorted(_PROVIDER_HANDLERS))
        raise CaptionGenerationError(
            f"Provider '{provider}' is not enabled yet. Currently available: {available}."
        )

    try:
        api_key = get_api_key(normalized_provider)
        model = get_model_name(normalized_provider)
    except ConfigurationError as exc:
        raise CaptionGenerationError(str(exc)) from exc

    return handler(prompt, api_key, model, system_instruction, temperature)


_run_prompt = run_prompt


def generate_caption(
    topic: str,
    tone: str = "casual",
    platform: str = "general",
    length: str = "medium",
    include_hashtags: bool = True,
    provider: str = DEFAULT_PROVIDER,
) -> str:
    """Week 1 compatible function: generate 3 unique social media captions.

    Args:
        topic: Subject to generate captions about (must be non-empty).
        tone: Writing style ('casual', 'professional', 'friendly', 'funny', or 'motivational').
        platform: Target platform ('general', 'instagram', 'linkedin', or 'facebook').
        length: Target caption length ('short', 'medium', or 'long').
        include_hashtags: Whether to include topic-relevant hashtags.
        provider: LLM backend name (currently 'gemini'; extensible for 'groq').

    Returns:
        Formatted text containing Caption 1, Caption 2, and Caption 3.
    """
    if not isinstance(topic, str) or not topic.strip():
        raise ValueError("Topic cannot be empty. Please enter a valid topic.")

    clean_topic = topic.strip()
    normalized_tone = _validate_choice(tone, SUPPORTED_TONES, "Tone")
    normalized_platform = _validate_choice(platform, SUPPORTED_PLATFORMS, "Platform")
    normalized_length = _validate_choice(length, SUPPORTED_LENGTHS, "Length")

    prompt = build_caption_prompt(
        topic=clean_topic,
        tone=normalized_tone,
        platform=normalized_platform,
        length=normalized_length,
        include_hashtags=include_hashtags,
    )

    return _run_prompt(
        prompt,
        provider=provider,
        system_instruction=_WEEK1_SYSTEM_INSTRUCTION,
    )


def generate_single_caption(
    topic: str,
    tone: str = "friendly",
    provider: str = DEFAULT_PROVIDER,
) -> str:
    """Generate a single social media caption using Week 2 prompt templates."""
    prompt = prompts.caption(topic, tone)
    return _run_prompt(prompt, provider=provider)


def generate_tweet(
    topic: str,
    use_few_shot: bool = True,
    provider: str = DEFAULT_PROVIDER,
) -> str:
    """Generate a Twitter/X post using either few-shot or zero-shot prompting."""
    prompt = prompts.tweet(topic, use_few_shot=use_few_shot)
    return _run_prompt(prompt, provider=provider)


def compare_tweet_prompting(
    topic: str,
    provider: str = DEFAULT_PROVIDER,
) -> dict[str, str]:
    """Generate both zero-shot and few-shot tweets for side-by-side comparison."""
    return {
        "without_few_shot": generate_tweet(topic, use_few_shot=False, provider=provider),
        "with_few_shot": generate_tweet(topic, use_few_shot=True, provider=provider),
    }


def generate_blog_outline(
    topic: str,
    provider: str = DEFAULT_PROVIDER,
) -> str:
    """Generate a blog title and 4–6 numbered section headings with descriptions."""
    prompt = prompts.blog_outline(topic)
    return _run_prompt(prompt, provider=provider)


def regenerate_content(
    content_type: str,
    topic: str,
    previous_output: str,
    instruction: str,
    provider: str = DEFAULT_PROVIDER,
) -> str:
    """Regenerate previous content using a user-supplied modification instruction."""
    prompt = prompts.regenerate(
        content_type=content_type,
        topic=topic,
        previous_output=previous_output,
        instruction=instruction,
    )
    return _run_prompt(prompt, provider=provider)
