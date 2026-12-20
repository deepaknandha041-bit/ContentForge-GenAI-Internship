"""Reusable prompt templates for ContentForge (Week 2)."""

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

