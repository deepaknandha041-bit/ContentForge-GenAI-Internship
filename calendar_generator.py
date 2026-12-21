"""Weekly content calendar generation, JSON validation, and retry logic (Week 3)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Callable

import generator
import prompts
from calendar_storage import (
    DEFAULT_CALENDAR_FILE,
    REQUIRED_CALENDAR_FIELDS,
    load_calendar,
    save_calendar,
)
from config import DEFAULT_PROVIDER

DEFAULT_DAYS: tuple[str, ...] = prompts.DEFAULT_CALENDAR_DAYS
DEFAULT_MAX_RETRIES = 2

PromptRunner = Callable[..., str]


class CalendarValidationError(ValueError):
    """Raised when model output is not valid calendar JSON matching the schema."""


class CalendarGenerationError(generator.CaptionGenerationError):
    """Raised when calendar generation fails after retries or API/config errors."""


def strip_markdown_code_fences(text: str) -> str:
    """Remove surrounding markdown code fences (e.g., ```json ... ```) if present."""
    cleaned = text.strip()
    fence_match = re.match(
        r"^```(?:json)?\s*(.*?)\s*```\s*$",
        cleaned,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if fence_match:
        return fence_match.group(1).strip()
    return cleaned


def parse_and_validate(response_text: str) -> list[dict[str, Any]]:
    """Parse Gemini response text as JSON and validate the 5-field calendar schema.

    Args:
        response_text: Raw text returned by the LLM.

    Returns:
        A validated list of content calendar dictionaries.

    Raises:
        CalendarValidationError: If the text is empty, invalid JSON, not a JSON
            array, or if any item fails schema/type validation.
    """
    if not isinstance(response_text, str) or not response_text.strip():
        raise CalendarValidationError(
            "Model response is empty; expected a JSON array of calendar items."
        )

    cleaned_text = strip_markdown_code_fences(response_text)

    try:
        parsed = json.loads(cleaned_text)
    except json.JSONDecodeError as exc:
        raise CalendarValidationError(
            f"Invalid JSON syntax at line {exc.lineno}, column {exc.colno}: {exc.msg}."
        ) from exc

    if not isinstance(parsed, list):
        raise CalendarValidationError(
            f"Expected a JSON array (list), but got {type(parsed).__name__}."
        )

    if not parsed:
        raise CalendarValidationError(
            "JSON array is empty; expected at least one content calendar item."
        )

    validated_items: list[dict[str, Any]] = []
    for index, item in enumerate(parsed, start=1):
        if not isinstance(item, dict):
            raise CalendarValidationError(
                f"Item {index} must be a JSON object, got {type(item).__name__}."
            )

        missing_keys = [key for key in REQUIRED_CALENDAR_FIELDS if key not in item]
        if missing_keys:
            missing_str = ", ".join(missing_keys)
            raise CalendarValidationError(
                f"Item {index} is missing required field(s): {missing_str}."
            )

        normalized: dict[str, Any] = {}
        for field in ("day", "type", "topic", "text"):
            value = item[field]
            if not isinstance(value, str) or not value.strip():
                raise CalendarValidationError(
                    f"Item {index} field '{field}' must be a non-empty string."
                )
            normalized[field] = value.strip()

        hashtags = item["hashtags"]
        if not isinstance(hashtags, list):
            raise CalendarValidationError(
                f"Item {index} field 'hashtags' must be a list of strings."
            )

        clean_tags: list[str] = []
        for tag in hashtags:
            if not isinstance(tag, str) or not tag.strip():
                raise CalendarValidationError(
                    f"Item {index} field 'hashtags' must contain only non-empty strings."
                )
            stripped_tag = tag.strip().replace(" ", "")
            normalized_tag = stripped_tag if stripped_tag.startswith("#") else f"#{stripped_tag}"
            if normalized_tag == "#":
                raise CalendarValidationError(
                    f"Item {index} field 'hashtags' contains an empty '#' tag."
                )
            if normalized_tag not in clean_tags:
                clean_tags.append(normalized_tag)
        normalized["hashtags"] = clean_tags

        validated_items.append(normalized)

    return validated_items


def _request_valid_calendar_items(
    initial_prompt: str,
    expected_count: int | None = None,
    max_retries: int = DEFAULT_MAX_RETRIES,
    provider: str = DEFAULT_PROVIDER,
    prompt_runner: PromptRunner | None = None,
) -> list[dict[str, Any]]:
    """Send a JSON prompt and retry up to max_retries times if validation fails."""
    if max_retries < 0:
        raise ValueError("max_retries cannot be negative.")

    runner = prompt_runner or generator.run_prompt
    current_prompt = initial_prompt
    total_attempts = max_retries + 1

    for attempt in range(total_attempts):
        raw_response = runner(
            current_prompt,
            provider=provider,
            system_instruction=prompts.CALENDAR_SYSTEM_PROMPT,
            temperature=0.4,
        )

        try:
            items = parse_and_validate(raw_response)
            if expected_count is not None and len(items) != expected_count:
                raise CalendarValidationError(
                    f"Expected {expected_count} calendar item(s), but received {len(items)}."
                )
            return items
        except CalendarValidationError as exc:
            if attempt >= max_retries:
                raise CalendarGenerationError(
                    f"Failed to get valid calendar JSON after {total_attempts} attempt(s). "
                    f"Last validation error: {exc}"
                ) from exc

            retry_num = attempt + 1
            print(
                f"Warning: JSON validation failed ({exc}) "
                f"Retrying ({retry_num}/{max_retries})..."
            )
            current_prompt = prompts.fix_invalid_json(
                previous_response=raw_response,
                error_message=str(exc),
                expected_count=expected_count,
            )

    raise CalendarGenerationError("Unable to generate a valid content calendar.")


def generate_calendar(
    topics: list[str],
    days: list[str] | None = None,
    brand_voice: str | None = None,
    content_type: str = "mixed",
    max_retries: int = DEFAULT_MAX_RETRIES,
    provider: str = DEFAULT_PROVIDER,
    prompt_runner: PromptRunner | None = None,
) -> list[dict[str, Any]]:
    """Generate a structured weekly content calendar in one model request (with retries).

    Args:
        topics: Non-empty list of topics to assign across the requested days.
        days: Non-empty list of day names (defaults to Monday–Sunday).
        brand_voice: Optional brand voice style for generated text.
        content_type: Desired format ('mixed', 'caption', 'tweet', or 'blog_outline').
        max_retries: Maximum number of automatic JSON-repair retries (default 2).
        provider: LLM provider name (default 'gemini').
        prompt_runner: Optional custom callable for testing without live API calls.

    Returns:
        Validated list of calendar dictionaries (matching the JSON array schema).
    """
    target_days = list(DEFAULT_DAYS) if days is None else list(days)
    prompt = prompts.weekly_calendar(
        topics=list(topics),
        days=target_days,
        brand_voice=brand_voice,
        content_type=content_type,
    )

    return _request_valid_calendar_items(
        initial_prompt=prompt,
        expected_count=len(target_days),
        max_retries=max_retries,
        provider=provider,
        prompt_runner=prompt_runner,
    )


def regenerate_day(
    day: str,
    instruction: str = "",
    topic: str | None = None,
    brand_voice: str | None = None,
    calendar: list[dict[str, Any]] | None = None,
    save: bool = True,
    filepath: str | Path = DEFAULT_CALENDAR_FILE,
    max_retries: int = DEFAULT_MAX_RETRIES,
    provider: str = DEFAULT_PROVIDER,
    prompt_runner: PromptRunner | None = None,
) -> list[dict[str, Any]]:
    """Regenerate only the selected day's content while keeping all other days unchanged.

    Args:
        day: Name of the day to regenerate (e.g., 'Wednesday').
        instruction: Optional modification instruction (e.g., 'Make it more engaging').
        topic: Optional replacement topic; keeps the day's existing topic when omitted.
        brand_voice: Optional brand voice style for the regenerated day.
        calendar: Optional in-memory calendar list; loads from filepath when omitted.
        save: When True (default), saves the updated calendar to filepath.
        filepath: Path to calendar.json.
        max_retries: Maximum number of automatic JSON-repair retries (default 2).
        provider: LLM provider name (default 'gemini').
        prompt_runner: Optional custom callable for testing without live API calls.

    Returns:
        The full updated calendar list.
    """
    if not isinstance(day, str) or not day.strip():
        raise ValueError("Day cannot be empty. Please enter a valid day name.")

    source_calendar = load_calendar(filepath=filepath) if calendar is None else list(calendar)
    if not source_calendar:
        raise CalendarGenerationError(
            "No saved content calendar found. Generate a weekly content calendar first."
        )

    normalized_day = day.strip().lower()
    target_index = next(
        (idx for idx, entry in enumerate(source_calendar) if entry["day"].strip().lower() == normalized_day),
        None,
    )
    if target_index is None:
        available_days = ", ".join(entry["day"] for entry in source_calendar)
        raise ValueError(
            f"Day '{day.strip()}' was not found in the saved calendar. "
            f"Available days: {available_days}."
        )

    existing_entry = source_calendar[target_index]
    target_day = existing_entry["day"]
    target_topic = existing_entry["topic"] if topic is None or not topic.strip() else topic.strip()

    prompt = prompts.calendar_day_regeneration(
        day=target_day,
        topic=target_topic,
        previous_item=existing_entry,
        instruction=instruction,
        brand_voice=brand_voice,
    )

    items = _request_valid_calendar_items(
        initial_prompt=prompt,
        expected_count=1,
        max_retries=max_retries,
        provider=provider,
        prompt_runner=prompt_runner,
    )

    updated_entry = dict(items[0])
    updated_entry["day"] = target_day
    updated_entry["topic"] = target_topic

    updated_calendar = list(source_calendar)
    updated_calendar[target_index] = updated_entry
    if save:
        save_calendar(updated_calendar, filepath=filepath)
    return updated_calendar
