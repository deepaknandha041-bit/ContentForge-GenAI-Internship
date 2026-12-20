"""Interactive Week 1, 2, and 3 command-line interface for ContentForge."""

from __future__ import annotations

from calendar_generator import generate_calendar, regenerate_day
from calendar_storage import display_calendar, load_calendar, save_calendar
from generator import (
    CaptionGenerationError,
    compare_tweet_prompting,
    generate_blog_outline,
    generate_single_caption,
    generate_tweet,
    regenerate_content,
)
from history import ContentHistory
from prompts import (
    DEFAULT_CALENDAR_DAYS,
    SAMPLE_WEEKLY_TOPICS,
    SUPPORTED_CAPTION_TONES,
)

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


def _prompt_weekly_topics(days: list[str]) -> list[str] | None:
    """Prompt the user for weekly calendar topics using day-by-day, CSV, or sample mode."""
    print("\nHow would you like to provide topics?")
    print("  1. Enter 7 topics (one per day: Monday–Sunday)")
    print("  2. Enter comma-separated topics")
    print("  3. Use 7 sample AI topics")

    while True:
        mode = input("Select topic input mode (1-3, default 1): ").strip()
        if not mode or mode == "1":
            topics: list[str] = []
            for day in days:
                topic = _prompt_non_empty(f"Enter topic for {day}: ", f"{day} topic")
                if topic is None:
                    return None
                topics.append(topic)
            return topics

        if mode == "2":
            while True:
                raw_topics = _prompt_non_empty(
                    "Enter topics separated by commas: ",
                    "Topics",
                )
                if raw_topics is None:
                    return None
                parsed = [item.strip() for item in raw_topics.split(",") if item.strip()]
                if parsed:
                    return parsed
                print("Error: Please enter at least one valid topic.")

        if mode == "3":
            print("\nUsing sample AI topics:")
            for day, topic in zip(days, SAMPLE_WEEKLY_TOPICS):
                print(f"  - {day}: {topic}")
            return list(SAMPLE_WEEKLY_TOPICS)

        print(f"Invalid mode '{mode}'. Please enter 1, 2, or 3.")


def _print_menu() -> None:
    """Display the main ContentForge CLI menu (Weeks 1, 2, and 3)."""
    print("\n========================================")
    print("CONTENTFORGE – AI CONTENT GENERATOR")
    print("========================================")
    print("1. Generate Caption")
    print("2. Generate Tweet")
    print("3. Generate Blog Outline")
    print("4. View History")
    print("5. Regenerate Last Content")
    print("6. Compare Few-Shot Tweet Prompting")
    print("7. Generate Weekly Content Calendar")
    print("8. View Calendar")
    print("9. Regenerate One Calendar Day")
    print("10. Quit")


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


def _handle_generate_calendar() -> None:
    """Generate a 7-day structured JSON content calendar and save it to calendar.json."""
    days = list(DEFAULT_CALENDAR_DAYS)
    topics = _prompt_weekly_topics(days)
    if topics is None:
        return

    print("\nGenerating 7-day content calendar in structured JSON...\n")
    calendar = generate_calendar(topics=topics, days=days)
    if save_calendar(calendar):
        print("Saved weekly content calendar to calendar.json.")
    display_calendar(calendar)


def _handle_view_calendar() -> None:
    """Load and display the saved content calendar as a terminal table."""
    calendar = load_calendar()
    display_calendar(calendar)


def _handle_regenerate_day() -> None:
    """Regenerate a single day in the saved calendar while leaving other days untouched."""
    calendar = load_calendar()
    if not calendar:
        print("\nNo content calendar found yet. Generate a weekly content calendar first.")
        return

    available_days = ", ".join(entry["day"] for entry in calendar)
    print(f"\nAvailable days: {available_days}")
    day = _prompt_non_empty("Enter the day to regenerate: ", "Day")
    if day is None:
        return

    instruction = input(
        "Enter modification instruction (or press Enter for a fresh version): "
    ).strip()

    print(f"\nRegenerating content for {day}...\n")
    updated_calendar = regenerate_day(day=day, instruction=instruction)
    print(f"Updated {day} in calendar.json while keeping all other days unchanged.")
    display_calendar(updated_calendar)


def run_cli() -> None:
    """Run the interactive ContentForge CLI with history and calendar persistence."""
    history = ContentHistory()
    loaded_history = history.load_history()
    if loaded_history:
        print(f"Loaded {len(loaded_history)} saved item(s) from history.json.")

    loaded_calendar = load_calendar()
    if loaded_calendar:
        print(f"Loaded {len(loaded_calendar)}-day content calendar from calendar.json.")

    handlers = {
        "1": lambda: _handle_caption(history),
        "2": lambda: _handle_tweet(history),
        "3": lambda: _handle_blog_outline(history),
        "4": lambda: history.view_history(),
        "5": lambda: _handle_regenerate(history),
        "6": lambda: _handle_compare_tweets(history),
        "7": _handle_generate_calendar,
        "8": _handle_view_calendar,
        "9": _handle_regenerate_day,
    }

    try:
        while True:
            _print_menu()
            try:
                choice = input("\nChoose an option (1-10): ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nExiting ContentForge...")
                break

            if choice == "10" or choice.lower() in ("quit", "exit"):
                print("\nSaving history and exiting ContentForge. Goodbye!")
                break

            action = handlers.get(choice)
            if action is None:
                print(f"Invalid choice '{choice}'. Please enter a number from 1 to 10.")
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
