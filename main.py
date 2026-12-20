"""Interactive Week 2 command-line interface for ContentForge."""

from __future__ import annotations

from generator import (
    CaptionGenerationError,
    compare_tweet_prompting,
    generate_blog_outline,
    generate_single_caption,
    generate_tweet,
    regenerate_content,
)
from history import ContentHistory
from prompts import SUPPORTED_CAPTION_TONES

_TONE_ALIASES: dict[str, str] = {
    "1": "professional",
    "professional": "professional",
    "2": "friendly",
    "friendly": "friendly",
    "3": "funny",
    "funny": "funny",
    "4": "motivational",
    "motivational": "motivational",
    "casual": "casual",
}


def _prompt_non_empty(prompt_text: str, field_name: str) -> str | None:
    """Prompt until a non-empty value is entered; return None on EOF/interrupt."""
    while True:
        raw = input(prompt_text).strip()
        if raw:
            return raw
        print(f"Error: {field_name} cannot be empty. Please try again.")


def _prompt_caption_tone() -> str:
    """Prompt the user to select a Week 2 caption tone (defaults to friendly)."""
    print("\nSelect a tone:")
    print("  1. Professional")
    print("  2. Friendly (default)")
    print("  3. Funny")
    print("  4. Motivational")

    while True:
        choice = input("Enter tone choice (1-4 or name): ").strip().lower()
        if not choice:
            return "friendly"
        if choice in _TONE_ALIASES:
            return _TONE_ALIASES[choice]
        allowed = ", ".join(SUPPORTED_CAPTION_TONES)
        print(f"Invalid tone '{choice}'. Choose 1-4 or one of: {allowed}.")


def _print_menu() -> None:
    """Display the main ContentForge Week 2 CLI menu."""
    print("\n========================================")
    print("CONTENTFORGE – AI CONTENT GENERATOR")
    print("========================================")
    print("1. Generate Caption")
    print("2. Generate Tweet")
    print("3. Generate Blog Outline")
    print("4. View History")
    print("5. Regenerate Last Content")
    print("6. Compare Few-Shot Tweet Prompting")
    print("7. Quit")


def _handle_caption(history: ContentHistory) -> None:
    """Generate a caption, print it, and save it to history."""
    topic = _prompt_non_empty("Enter a topic: ", "Topic")
    if topic is None:
        return
    tone = _prompt_caption_tone()

    print("\nGenerating caption...\n")
    output = generate_single_caption(topic=topic, tone=tone)
    print(output)
    history.add_entry("caption", topic, output)


def _handle_tweet(history: ContentHistory) -> None:
    """Generate a few-shot tweet, print it, and save it to history."""
    topic = _prompt_non_empty("Enter a topic: ", "Topic")
    if topic is None:
        return

    print("\nGenerating tweet...\n")
    output = generate_tweet(topic=topic, use_few_shot=True)
    print(output)
    history.add_entry("tweet", topic, output)


def _handle_blog_outline(history: ContentHistory) -> None:
    """Generate a blog outline, print it, and save it to history."""
    topic = _prompt_non_empty("Enter a topic: ", "Topic")
    if topic is None:
        return

    print("\nGenerating blog outline...\n")
    output = generate_blog_outline(topic=topic)
    print(output)
    history.add_entry("blog_outline", topic, output)


def _handle_regenerate(history: ContentHistory) -> None:
    """Revise the most recent content entry using a user modification instruction."""
    last_entry = history.get_last_entry()
    if last_entry is None:
        print("\nNo content history found. Generate a caption, tweet, or blog outline first.")
        return

    print("\n--- Last Generated Content ---")
    print(f"Type : {last_entry['type']}")
    print(f"Topic: {last_entry['topic']}")
    print("Output:")
    print(last_entry["output"])
    print("------------------------------")

    print("\nExample instructions: Make it shorter | Make it more professional | Use simpler English")
    instruction = _prompt_non_empty("Enter modification instruction: ", "Modification instruction")
    if instruction is None:
        return

    print("\nRegenerating content...\n")
    updated_output = regenerate_content(
        content_type=last_entry["type"],
        topic=last_entry["topic"],
        previous_output=last_entry["output"],
        instruction=instruction,
    )
    print(updated_output)
    history.add_entry(last_entry["type"], last_entry["topic"], updated_output)


def _handle_compare_tweets(history: ContentHistory) -> None:
    """Generate and display zero-shot vs. few-shot tweets side by side."""
    topic = _prompt_non_empty("Enter a topic to compare: ", "Topic")
    if topic is None:
        return

    print("\nGenerating tweets (without vs. with few-shot examples)...\n")
    results = compare_tweet_prompting(topic=topic)

    print("--- 1. Tweet WITHOUT Few-Shot Examples (Zero-Shot) ---")
    print(results["without_few_shot"])
    print("\n--- 2. Tweet WITH Few-Shot Examples ---")
    print(results["with_few_shot"])

    history.add_entry("tweet_zero_shot", topic, results["without_few_shot"])
    history.add_entry("tweet", topic, results["with_few_shot"])


def run_cli() -> None:
    """Run the interactive Week 2 ContentForge CLI with JSON history persistence."""
    history = ContentHistory()
    loaded = history.load_history()
    if loaded:
        print(f"Loaded {len(loaded)} saved item(s) from history.json.")

    handlers = {
        "1": lambda: _handle_caption(history),
        "2": lambda: _handle_tweet(history),
        "3": lambda: _handle_blog_outline(history),
        "4": lambda: history.view_history(),
        "5": lambda: _handle_regenerate(history),
        "6": lambda: _handle_compare_tweets(history),
    }

    try:
        while True:
            _print_menu()
            try:
                choice = input("\nChoose an option (1-7): ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nExiting ContentForge...")
                break

            if choice == "7" or choice.lower() in ("quit", "exit"):
                print("\nSaving history and exiting ContentForge. Goodbye!")
                break

            action = handlers.get(choice)
            if action is None:
                print(f"Invalid choice '{choice}'. Please enter a number from 1 to 7.")
                continue

            try:
                action()
            except (ValueError, CaptionGenerationError) as exc:
                print(f"\nError: {exc}")
            except (EOFError, KeyboardInterrupt):
                print("\nOperation cancelled. Returning to menu.")
            except Exception:
                print("\nAn unexpected error occurred. Please check your configuration and try again.")
    finally:
        history.save_history()


if __name__ == "__main__":
    run_cli()
