"""Interactive command-line interface for ContentForge."""

from __future__ import annotations

from config import SUPPORTED_LENGTHS, SUPPORTED_PLATFORMS, SUPPORTED_TONES
from generator import CaptionGenerationError, generate_caption

_EXIT_COMMANDS = frozenset({"quit", "exit"})

_TONE_ALIASES: dict[str, str] = {
    "1": "casual",
    "casual": "casual",
    "2": "professional",
    "professional": "professional",
    "3": "funny",
    "funny": "funny",
}

_PLATFORM_ALIASES: dict[str, str] = {
    "1": "general",
    "general": "general",
    "2": "instagram",
    "instagram": "instagram",
    "3": "linkedin",
    "linkedin": "linkedin",
    "4": "facebook",
    "facebook": "facebook",
}

_LENGTH_ALIASES: dict[str, str] = {
    "1": "short",
    "short": "short",
    "2": "medium",
    "medium": "medium",
    "3": "long",
    "long": "long",
}


def _prompt_choice(
    prompt_text: str,
    aliases: dict[str, str],
    default: str,
    valid_options: tuple[str, ...],
) -> str:
    """Prompt the user until a valid choice or empty default is entered."""
    while True:
        raw = input(prompt_text).strip().lower()
        if not raw:
            return default
        if raw in aliases:
            return aliases[raw]
        options_display = ", ".join(valid_options)
        print(f"Invalid option '{raw}'. Please choose one of: {options_display}.")


def _prompt_yes_no(prompt_text: str, default: bool = False) -> bool:
    """Prompt the user for a yes/no response with a default value."""
    while True:
        raw = input(prompt_text).strip().lower()
        if not raw:
            return default
        if raw in ("y", "yes"):
            return True
        if raw in ("n", "no"):
            return False
        print("Please enter 'y' for yes or 'n' for no.")


def _prompt_advanced_options() -> tuple[str, str, bool]:
    """Collect optional platform, length, and hashtag preferences."""
    if not _prompt_yes_no("Customize platform, length & hashtags? (y/N): ", default=False):
        return "general", "medium", True

    platform = _prompt_choice(
        "Platform [1] General (default), [2] Instagram, [3] LinkedIn, [4] Facebook: ",
        _PLATFORM_ALIASES,
        default="general",
        valid_options=SUPPORTED_PLATFORMS,
    )
    length = _prompt_choice(
        "Length [1] Short, [2] Medium (default), [3] Long: ",
        _LENGTH_ALIASES,
        default="medium",
        valid_options=SUPPORTED_LENGTHS,
    )
    include_hashtags = _prompt_yes_no("Include hashtags? (Y/n): ", default=True)
    return platform, length, include_hashtags


def run_cli() -> None:
    """Run the interactive ContentForge terminal loop."""
    print("========================================")
    print("Welcome to ContentForge!")
    print("Prompt-Powered Social Media Caption Generator")
    print("========================================")
    print("Type 'quit' at any time to exit.\n")

    first_turn = True

    while True:
        prompt_label = (
            "Enter a topic: "
            if first_turn
            else "\nEnter another topic or type 'quit' to exit: "
        )

        try:
            topic = input(prompt_label).strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting ContentForge. Goodbye!")
            break

        if topic.lower() in _EXIT_COMMANDS:
            print("Thank you for using ContentForge. Goodbye!")
            break

        if not topic:
            print("Error: Topic cannot be empty. Please enter a valid topic.")
            first_turn = False
            continue

        try:
            tone = _prompt_choice(
                "Select tone [1] Casual (default), [2] Professional, [3] Funny: ",
                _TONE_ALIASES,
                default="casual",
                valid_options=SUPPORTED_TONES,
            )
            platform, length, include_hashtags = _prompt_advanced_options()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting ContentForge. Goodbye!")
            break

        print("\nGenerating captions...\n")

        try:
            captions = generate_caption(
                topic=topic,
                tone=tone,
                platform=platform,
                length=length,
                include_hashtags=include_hashtags,
            )
            print(captions)
        except (ValueError, CaptionGenerationError) as exc:
            print(f"Error: {exc}")
        except Exception:
            print("An unexpected error occurred. Please check your configuration and try again.")

        first_turn = False


if __name__ == "__main__":
    run_cli()
