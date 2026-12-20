"""JSON persistence and terminal table formatting for weekly content calendars."""

from __future__ import annotations

import json
import shutil
import textwrap
from pathlib import Path
from typing import Any

DEFAULT_CALENDAR_FILE = Path(__file__).resolve().parent / "calendar.json"
REQUIRED_CALENDAR_FIELDS: tuple[str, ...] = ("day", "type", "topic", "text", "hashtags")


def is_valid_calendar_item(item: Any) -> bool:
    """Return True if an object matches the 5-field content calendar item schema."""
    if not isinstance(item, dict):
        return False

    for field in ("day", "type", "topic", "text"):
        value = item.get(field)
        if not isinstance(value, str) or not value.strip():
            return False

    hashtags = item.get("hashtags")
    if not isinstance(hashtags, list):
        return False

    return all(isinstance(tag, str) and bool(tag.strip()) for tag in hashtags)


def _normalize_calendar_item(item: dict[str, Any]) -> dict[str, Any]:
    """Return a clean copy of a validated calendar item containing all 5 fields."""
    return {
        "day": item["day"].strip(),
        "type": item["type"].strip(),
        "topic": item["topic"].strip(),
        "text": item["text"].strip(),
        "hashtags": [tag.strip() for tag in item["hashtags"]],
    }


def save_calendar(
    calendar: list[dict[str, Any]],
    filepath: str | Path = DEFAULT_CALENDAR_FILE,
) -> bool:
    """Save a validated content calendar list to calendar.json using UTF-8 encoding."""
    if not isinstance(calendar, list):
        raise ValueError("Calendar must be a list of calendar item dictionaries.")

    normalized_items: list[dict[str, Any]] = []
    for index, item in enumerate(calendar, start=1):
        if not is_valid_calendar_item(item):
            raise ValueError(
                f"Calendar item {index} does not match the required 5-field schema."
            )
        normalized_items.append(_normalize_calendar_item(item))

    target_path = Path(filepath)
    try:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        with target_path.open("w", encoding="utf-8") as file:
            json.dump(normalized_items, file, indent=2, ensure_ascii=False)
        return True
    except OSError as exc:
        print(f"Warning: Could not save calendar to '{target_path.name}': {exc}")
        return False


def load_calendar(
    filepath: str | Path = DEFAULT_CALENDAR_FILE,
) -> list[dict[str, Any]]:
    """Load saved calendar items from JSON, handling missing or invalid files safely."""
    target_path = Path(filepath)
    if not target_path.exists():
        return []

    try:
        raw_text = target_path.read_text(encoding="utf-8").strip()
        if not raw_text:
            return []
        data = json.loads(raw_text)
    except (OSError, json.JSONDecodeError):
        print(
            f"Warning: '{target_path.name}' contains invalid JSON or could not be read. "
            "Starting with an empty calendar."
        )
        return []

    if not isinstance(data, list):
        print(
            f"Warning: '{target_path.name}' must store a JSON array. "
            "Starting with an empty calendar."
        )
        return []

    valid_items: list[dict[str, Any]] = []
    for item in data:
        if is_valid_calendar_item(item):
            valid_items.append(_normalize_calendar_item(item))

    return valid_items


def _wrap_cell(text: str, width: int) -> list[str]:
    """Wrap cell text cleanly to fit inside a fixed-width table column."""
    lines: list[str] = []
    for paragraph in text.splitlines() or [""]:
        wrapped = textwrap.wrap(
            paragraph,
            width=width,
            break_long_words=True,
            break_on_hyphens=True,
        )
        lines.extend(wrapped or [""])
    return lines or [""]


def format_calendar_table(calendar: list[dict[str, Any]]) -> str:
    """Format calendar items into a clean, readable terminal table."""
    if not calendar:
        return "No content calendar found yet. Generate a weekly content calendar first!"

    terminal_width = shutil.get_terminal_size(fallback=(96, 24)).columns
    # Fixed borders take 16 characters across 5 columns: "| a | b | c | d | e |"
    usable_width = max(78, min(terminal_width, 130) - 16)
    day_w = 9
    type_w = 10
    remaining = usable_width - day_w - type_w
    topic_w = max(16, int(remaining * 0.27))
    hashtags_w = max(16, int(remaining * 0.27))
    text_w = max(24, remaining - topic_w - hashtags_w)

    widths = [day_w, type_w, topic_w, text_w, hashtags_w]
    headers = ["Day", "Type", "Topic", "Generated Text", "Hashtags"]
    border = "+" + "+".join("-" * (w + 2) for w in widths) + "+"

    def format_row_lines(values: list[str]) -> list[str]:
        wrapped_cols = [_wrap_cell(value, width) for value, width in zip(values, widths)]
        row_height = max(len(col) for col in wrapped_cols)
        lines: list[str] = []
        for line_idx in range(row_height):
            cells = [
                (col[line_idx] if line_idx < len(col) else "").ljust(width)
                for col, width in zip(wrapped_cols, widths)
            ]
            lines.append("| " + " | ".join(cells) + " |")
        return lines

    table_lines = [border]
    table_lines.extend(format_row_lines(headers))
    table_lines.append(border)

    for entry in calendar:
        hashtags_str = " ".join(entry.get("hashtags", []))
        row_values = [
            str(entry.get("day", "")),
            str(entry.get("type", "")),
            str(entry.get("topic", "")),
            str(entry.get("text", "")),
            hashtags_str,
        ]
        table_lines.extend(format_row_lines(row_values))
        table_lines.append(border)

    return "\n".join(table_lines)


def display_calendar(calendar: list[dict[str, Any]]) -> None:
    """Print the formatted content calendar table (or empty-state message)."""
    if not calendar:
        print("\nNo content calendar found yet. Generate a weekly content calendar first!")
        return

    print(f"\n=== Weekly Content Calendar ({len(calendar)} day(s)) ===")
    print(format_calendar_table(calendar))
