"""Reusable prompt templates for ContentForge (Week 2, 3 & 4)."""

from __future__ import annotations

SYSTEM_PROMPT = (
    "You are a social media assistant that writes concise, engaging, and "
    "platform-appropriate content. Follow the user's topic, tone, and "
    "formatting instructions. Avoid irrelevant information."
)

CAPTION_TONE_GUIDELINES: dict[str, str] = {
    "professional": "Polished, authoritative, insightful, and suitable for industry peers.",
    "friendly": "Warm, approachable, conversational, and relatable for everyday readers.",
    "funny": "Playful, clever, and witty with light humor that still fits the topic.",
    "motivational": "Inspiring, uplifting, action-oriented, and encouraging.",
    "casual": "Relaxed, natural, and everyday conversational style.",
}

SUPPORTED_CAPTION_TONES: tuple[str, ...] = (
    "professional",
    "friendly",
    "funny",
    "motivational",
)


def _clean_topic(topic: str) -> str:
    """Validate and trim a user-supplied topic string."""
    if not isinstance(topic, str) or not topic.strip():
        raise ValueError("Topic cannot be empty. Please provide a valid topic.")
    return topic.strip()


def caption(topic: str, tone: str = "friendly") -> str:
    """Build a parameterized prompt for generating a single social media caption.

    Args:
        topic: Subject to write about.
        tone: Desired style ('professional', 'friendly', 'funny', 'motivational', or 'casual').

    Returns:
        Formatted prompt string ready for the Gemini API.
    """
    clean_topic = _clean_topic(topic)
    if not isinstance(tone, str) or not tone.strip():
        raise ValueError("Tone cannot be empty.")

    normalized_tone = tone.strip().lower()
    if normalized_tone not in CAPTION_TONE_GUIDELINES:
        allowed = ", ".join(SUPPORTED_CAPTION_TONES)
        raise ValueError(
            f"Unsupported tone '{tone}'. Choose from: {allowed}."
        )

    tone_guide = CAPTION_TONE_GUIDELINES[normalized_tone]

    return (
        f'Write 1 clear, engaging social media caption about: "{clean_topic}".\n\n'
        "Instructions:\n"
        f"- Tone: {normalized_tone.capitalize()} ({tone_guide})\n"
        "- Length: 2 to 3 concise sentences.\n"
        "- Include 3 to 4 relevant hashtags at the end.\n"
        "- Return only the caption text without any intro or explanation."
    )


def tweet(topic: str, use_few_shot: bool = True) -> str:
    """Build a Twitter/X post prompt with optional few-shot examples.

    Args:
        topic: Subject to tweet about.
        use_few_shot: When True, includes 2 example topic/tweet pairs to guide
            style, length, and formatting.

    Returns:
        Formatted prompt string ready for the Gemini API.
    """
    clean_topic = _clean_topic(topic)

    base_instruction = (
        "Write 1 concise, engaging Twitter/X post under 280 characters.\n"
        "Include a strong hook, clear value or insight, and 1 to 2 relevant hashtags.\n"
        "Return only the tweet text without labels or extra commentary.\n"
    )

    if not use_few_shot:
        return f"{base_instruction}\nTopic: {clean_topic}\nTweet:"

    few_shot_examples = (
        "\nFollow the style, punchy tone, and length of these examples:\n\n"
        "Example topic: Remote Work Productivity\n"
        "Example tweet: Deep work beats long hours every time. Block 90 minutes "
        "with notifications off, finish one real priority, and protect your energy. "
        "#Productivity #RemoteWork\n\n"
        "Example topic: Learning Python\n"
        "Example tweet: Don't wait until you finish 10 tutorials to build in Python. "
        "Write a messy 30-line script today—fixing real bugs teaches faster than "
        "watching slides. #Python #CodingJourney\n"
    )

    return (
        f"{base_instruction}"
        f"{few_shot_examples}\n"
        f"Now write a tweet for this topic:\n"
        f"Topic: {clean_topic}\n"
        "Tweet:"
    )


def tweet_zero_shot(topic: str) -> str:
    """Convenience helper that builds a tweet prompt without few-shot examples."""
    return tweet(topic, use_few_shot=False)


def blog_outline(topic: str) -> str:
    """Build a prompt that generates a blog title and 4–6 numbered section headings.

    Args:
        topic: Subject of the blog post.

    Returns:
        Formatted prompt string ready for the Gemini API.
    """
    clean_topic = _clean_topic(topic)

    return (
        f'Create a structured blog post outline about: "{clean_topic}".\n\n'
        "Instructions:\n"
        "- Start with one clear, engaging blog title.\n"
        "- Provide 4 to 6 numbered section headings.\n"
        "- Follow each heading with a concise one-line description.\n"
        "- Keep the format clean and consistent, exactly like this:\n\n"
        "Title: <Blog Title>\n\n"
        "1. <Section Heading> - <One-line description>\n"
        "2. <Section Heading> - <One-line description>\n"
        "3. <Section Heading> - <One-line description>\n"
        "4. <Section Heading> - <One-line description>\n\n"
        "- Return only the title and numbered outline with no extra commentary."
    )


def regenerate(
    content_type: str,
    topic: str,
    previous_output: str,
    instruction: str,
) -> str:
    """Build a prompt to revise previously generated content with a new instruction."""
    clean_topic = _clean_topic(topic)
    if not isinstance(previous_output, str) or not previous_output.strip():
        raise ValueError("Previous output cannot be empty.")
    if not isinstance(instruction, str) or not instruction.strip():
        raise ValueError("Modification instruction cannot be empty.")

    return (
        f"Revise the following {content_type} about \"{clean_topic}\" based on "
        "the user's modification instruction.\n\n"
        f"Modification instruction: {instruction.strip()}\n\n"
        "Previous content:\n"
        f"{previous_output.strip()}\n\n"
        "Return only the updated content, keeping it clear, accurate, and ready to use."
    )


STRUCTURED_JSON_RULE = (
    "Respond with only valid JSON matching the provided schema. "
    "Do not include markdown code fences, explanations, or additional text."
)

CALENDAR_SYSTEM_PROMPT = (
    "You are a social media content strategist. "
    f"{STRUCTURED_JSON_RULE}"
)

DEFAULT_CALENDAR_DAYS: tuple[str, ...] = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)

DEFAULT_BRAND_VOICE = "Professional and informative"

CALENDAR_CONTENT_TYPES: dict[str, str] = {
    "mixed": 'Vary content "type" across days (for example: "caption", "tweet", "post").',
    "caption": 'Set content "type" to "caption" for every day and write engaging social media captions.',
    "tweet": 'Set content "type" to "tweet" for every day and write punchy Twitter/X posts.',
    "blog_outline": (
        'Set content "type" to "blog_outline" for every day and write a concise '
        'blog title plus 3 to 4 short numbered section points inside "text".'
    ),
}

BRAND_VOICES: dict[str, str] = {
    "Professional and informative": (
        "Authoritative, clear, polished, and focused on practical insights for professionals."
    ),
    "Friendly and conversational": (
        "Warm, approachable, relatable, and written like a helpful peer."
    ),
    "Educational and beginner-friendly": (
        "Simple, clear, jargon-free explanations that welcome beginners."
    ),
    "Creative and engaging": (
        "Vivid opening hooks, storytelling energy, and memorable phrasing that invites comments."
    ),
}

SAMPLE_WEEKLY_TOPICS: tuple[str, ...] = (
    "Artificial Intelligence in Education",
    "Generative AI in Healthcare",
    "Machine Learning for Beginners",
    "AI Agents",
    "Responsible AI",
    "Future of Robotics",
    "Data Science Careers",
)

_CALENDAR_SCHEMA_BLOCK = (
    "Required JSON schema (an array of objects, each with these exact 5 keys):\n"
    '- "day": non-empty string (day of the week)\n'
    '- "type": non-empty string (e.g., "caption", "tweet", or "post")\n'
    '- "topic": non-empty string (topic for that day)\n'
    '- "text": non-empty string (engaging social media content ready to publish)\n'
    '- "hashtags": JSON array of 2 to 4 relevant hashtag strings (e.g., ["#AI", "#GenerativeAI"])\n\n'
    "Exact JSON example:\n"
    "[\n"
    "  {\n"
    '    "day": "Monday",\n'
    '    "type": "caption",\n'
    '    "topic": "Artificial Intelligence",\n'
    '    "text": "Your generated social media content",\n'
    '    "hashtags": ["#AI", "#GenerativeAI"]\n'
    "  }\n"
    "]"
)


def _format_brand_voice_line(brand_voice: str | None) -> str:
    """Build a brand voice guideline line if a brand voice is provided."""
    if not brand_voice or not brand_voice.strip():
        return ""
    clean_voice = brand_voice.strip()
    description = BRAND_VOICES.get(clean_voice, clean_voice)
    return f"- Brand voice ({clean_voice}): {description}\n"


def weekly_calendar(
    topics: list[str],
    days: list[str],
    brand_voice: str | None = None,
    content_type: str = "mixed",
) -> str:
    """Build a structured JSON prompt to generate a multi-day content calendar in one request."""
    if not isinstance(topics, (list, tuple)) or not topics:
        raise ValueError("Topics list cannot be empty.")
    if not isinstance(days, (list, tuple)) or not days:
        raise ValueError("Days list cannot be empty.")

    normalized_type = (content_type or "mixed").strip().lower().replace(" ", "_")
    if normalized_type not in CALENDAR_CONTENT_TYPES:
        allowed_types = ", ".join(CALENDAR_CONTENT_TYPES)
        raise ValueError(
            f"Unsupported content_type '{content_type}'. Choose from: {allowed_types}."
        )

    clean_topics = [_clean_topic(topic) for topic in topics]
    clean_days = []
    for day in days:
        if not isinstance(day, str) or not day.strip():
            raise ValueError("Each day must be a non-empty string.")
        clean_days.append(day.strip())

    schedule_lines = []
    for index, day in enumerate(clean_days):
        assigned_topic = clean_topics[index % len(clean_topics)]
        schedule_lines.append(f"- {day}: {assigned_topic}")
    schedule_text = "\n".join(schedule_lines)
    brand_voice_line = _format_brand_voice_line(brand_voice)
    type_guideline = CALENDAR_CONTENT_TYPES[normalized_type]
    length_guideline = (
        '- Keep "text" structured and concise (under 360 characters), with a short title and numbered outline points.'
        if normalized_type == "blog_outline"
        else '- Keep "text" concise (under 240 characters), engaging, and platform-ready.'
    )

    return (
        f"Generate a {len(clean_days)}-day social media content calendar with one JSON "
        "object for each day listed below.\n\n"
        f"{STRUCTURED_JSON_RULE}\n\n"
        f"{_CALENDAR_SCHEMA_BLOCK}\n\n"
        "Schedule to generate (keep the exact day names and assigned topics):\n"
        f"{schedule_text}\n\n"
        "Guidelines:\n"
        f"- Return a JSON array with exactly {len(clean_days)} objects in the same day order.\n"
        f"- {type_guideline}\n"
        f"{brand_voice_line}"
        f"{length_guideline}\n"
        '- Do not repeat hashtags inside "text"; place 2 to 4 relevant hashtags only in "hashtags".'
    )


def calendar_day_regeneration(
    day: str,
    topic: str,
    previous_item: dict | None = None,
    instruction: str = "",
    brand_voice: str | None = None,
) -> str:
    """Build a structured JSON prompt to regenerate a single calendar day."""
    if not isinstance(day, str) or not day.strip():
        raise ValueError("Day cannot be empty.")
    clean_day = day.strip()
    clean_topic = _clean_topic(topic)

    previous_block = ""
    if isinstance(previous_item, dict) and previous_item.get("text"):
        previous_block = (
            "\nPrevious entry for reference (write a fresh, improved alternative):\n"
            f"- Type: {previous_item.get('type', 'caption')}\n"
            f"- Text: {previous_item.get('text', '')}\n"
        )

    instruction_block = (
        f"\nAdditional user instruction: {instruction.strip()}\n"
        if isinstance(instruction, str) and instruction.strip()
        else ""
    )
    brand_voice_line = _format_brand_voice_line(brand_voice)

    return (
        f'Regenerate the social media calendar entry for "{clean_day}" '
        f'about "{clean_topic}".\n\n'
        f"{STRUCTURED_JSON_RULE}\n\n"
        f"{_CALENDAR_SCHEMA_BLOCK}\n"
        f"{previous_block}"
        f"{instruction_block}\n"
        "Requirements:\n"
        "- Return a JSON array containing exactly 1 object matching the schema above.\n"
        f"{brand_voice_line}"
        '- Keep "text" concise (under 240 characters) and do not repeat hashtags inside "text".\n'
        f'- Set "day" to "{clean_day}" and "topic" to "{clean_topic}".'
    )


def fix_invalid_json(
    previous_response: str,
    error_message: str,
    expected_count: int | None = None,
) -> str:
    """Build a retry prompt asking Gemini to repair invalid or non-matching JSON."""
    count_rule = (
        f"- The JSON array must contain exactly {expected_count} object(s).\n"
        if expected_count is not None
        else ""
    )

    return (
        "Your previous response failed JSON parsing or schema validation.\n\n"
        f"{STRUCTURED_JSON_RULE}\n\n"
        f"Validation error:\n{error_message}\n\n"
        "Previous invalid response:\n"
        f"{previous_response}\n\n"
        f"{_CALENDAR_SCHEMA_BLOCK}\n\n"
        "Fix all issues and return ONLY the corrected valid JSON array.\n"
        f"{count_rule}"
        "- Ensure every item has non-empty string values for day, type, topic, text, "
        "and a JSON list of strings for hashtags."
    )


if __name__ == "__main__":
    sample_topic = "Artificial Intelligence in Education"
    print("=== SYSTEM PROMPT ===")
    print(SYSTEM_PROMPT)
    print("\n=== CAPTION PROMPT ===")
    print(caption(sample_topic, "motivational"))
    print("\n=== TWEET PROMPT (FEW-SHOT) ===")
    print(tweet(sample_topic))
    print("\n=== BLOG OUTLINE PROMPT ===")
    print(blog_outline(sample_topic))
    print("\n=== WEEKLY CALENDAR PROMPT ===")
    print(weekly_calendar([sample_topic, "AI Agents"], ["Monday", "Tuesday"]))

