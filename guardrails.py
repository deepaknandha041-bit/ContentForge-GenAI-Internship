"""Simple keyword-based input and output guardrails for ContentForge (Week 4).

Note: This module provides a basic, explainable keyword guardrail for beginner
educational workflows. It is not a substitute for full AI content moderation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Sequence

# Configurable list of banned keywords and phrases (matched case-insensitively
# using word boundaries to avoid unrelated substring matches).
DEFAULT_BANNED_WORDS: tuple[str, ...] = (
    "scam",
    "phishing",
    "malware",
    "ransomware",
    "clickbait",
    "spam",
    "get rich quick",
    "guaranteed profit",
    "fake news",
    "deepfake fraud",
    "hate speech",
    "violence",
    "illegal hack",
)

GUARDRAIL_LIMITATION_NOTE = (
    "This is a basic keyword-based guardrail designed for clarity and transparency; "
    "it is not a complete content moderation system."
)


@dataclass(frozen=True)
class GuardrailResult:
    """Structured outcome returned by ContentForge input and output guardrails."""

    passed: bool
    matched_words: tuple[str, ...]
    message: str


def _compile_word_pattern(term: str) -> re.Pattern[str]:
    """Compile a case-insensitive whole-word/phrase pattern for a banned term."""
    parts = [re.escape(part) for part in term.strip().split()]
    phrase_pattern = r"\s+".join(parts)
    return re.compile(rf"\b{phrase_pattern}\b", flags=re.IGNORECASE)


def find_banned_words(
    text: str,
    banned_words: Sequence[str] = DEFAULT_BANNED_WORDS,
) -> list[str]:
    """Return unique banned words/phrases matched as whole words in the text."""
    if not isinstance(text, str) or not text.strip():
        return []

    matches: list[str] = []
    seen: set[str] = set()

    for term in banned_words:
        if not isinstance(term, str) or not term.strip():
            continue
        cleaned_term = term.strip()
        pattern = _compile_word_pattern(cleaned_term)
        if pattern.search(text):
            lowered = cleaned_term.lower()
            if lowered not in seen:
                seen.add(lowered)
                matches.append(cleaned_term)

    return matches


def check_input_topics(
    topics: Sequence[str],
    banned_words: Sequence[str] = DEFAULT_BANNED_WORDS,
) -> GuardrailResult:
    """Scan user-provided topics before calling Gemini."""
    if not topics:
        return GuardrailResult(
            passed=False,
            matched_words=(),
            message="No topics provided. Please enter at least one topic.",
        )

    flagged_terms: list[str] = []
    seen: set[str] = set()
    flagged_topics: list[str] = []

    for topic in topics:
        if not isinstance(topic, str) or not topic.strip():
            continue
        matched = find_banned_words(topic, banned_words=banned_words)
        if matched:
            flagged_topics.append(topic.strip())
            for word in matched:
                if word.lower() not in seen:
                    seen.add(word.lower())
                    flagged_terms.append(word)

    if flagged_terms:
        terms_str = ", ".join(f"'{word}'" for word in flagged_terms)
        topics_str = "; ".join(f'"{item}"' for item in flagged_topics)
        return GuardrailResult(
            passed=False,
            matched_words=tuple(flagged_terms),
            message=(
                f"Input guardrail triggered: Topic(s) {topics_str} contain restricted "
                f"keyword(s) ({terms_str}). Please revise your topic and try again."
            ),
        )

    return GuardrailResult(
        passed=True,
        matched_words=(),
        message="Input topics passed safety guardrail check.",
    )


def check_generated_output(
    calendar_items: Sequence[dict[str, Any]],
    banned_words: Sequence[str] = DEFAULT_BANNED_WORDS,
) -> GuardrailResult:
    """Scan generated calendar text and hashtags for banned words after generation."""
    if not calendar_items:
        return GuardrailResult(
            passed=False,
            matched_words=(),
            message="No generated calendar items to check.",
        )

    flagged_terms: list[str] = []
    seen: set[str] = set()
    flagged_days: list[str] = []

    for index, item in enumerate(calendar_items, start=1):
        day_label = str(item.get("day", f"Item {index}")).strip() or f"Item {index}"
        text_to_scan = " ".join(
            [
                str(item.get("topic", "")),
                str(item.get("text", "")),
                " ".join(str(tag) for tag in item.get("hashtags", []) if isinstance(tag, str)),
            ]
        )
        matched = find_banned_words(text_to_scan, banned_words=banned_words)
        if matched:
            flagged_days.append(f"{day_label} ({', '.join(matched)})")
            for word in matched:
                if word.lower() not in seen:
                    seen.add(word.lower())
                    flagged_terms.append(word)

    if flagged_terms:
        return GuardrailResult(
            passed=False,
            matched_words=tuple(flagged_terms),
            message=(
                "Output guardrail flagged inappropriate keyword(s) in generated content: "
                f"{'; '.join(flagged_days)}. Flagged content was not saved."
            ),
        )

    return GuardrailResult(
        passed=True,
        matched_words=(),
        message="Generated calendar content passed safety guardrail check.",
    )
