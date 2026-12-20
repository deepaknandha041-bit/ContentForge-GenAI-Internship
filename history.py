"""In-memory and JSON-backed content history management for ContentForge."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

DEFAULT_HISTORY_FILE = Path(__file__).resolve().parent / "history.json"
_REQUIRED_KEYS = ("type", "topic", "output", "timestamp")


class ContentHistory:
    """Stores generated content entries in memory with JSON file persistence."""

    def __init__(self, filepath: str | Path = DEFAULT_HISTORY_FILE) -> None:
        """Initialize an empty history list linked to a JSON file path."""
        self.filepath = Path(filepath)
        self.entries: list[dict[str, str]] = []

    def add_entry(self, type: str, topic: str, output: str) -> dict[str, str]:
        """Add a generated content entry with a timestamp to in-memory history.

        Args:
            type: Content category (e.g., 'caption', 'tweet', 'blog_outline').
            topic: Topic entered by the user.
            output: Generated text returned by Gemini.

        Returns:
            The newly created history dictionary.
        """
        if not isinstance(type, str) or not type.strip():
            raise ValueError("Entry type cannot be empty.")
        if not isinstance(topic, str) or not topic.strip():
            raise ValueError("Entry topic cannot be empty.")
        if not isinstance(output, str) or not output.strip():
            raise ValueError("Entry output cannot be empty.")

        entry: dict[str, str] = {
            "type": type.strip(),
            "topic": topic.strip(),
            "output": output.strip(),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        self.entries.append(entry)
        return dict(entry)

    def view_history(self) -> list[dict[str, str]]:
        """Display all stored history entries clearly, or a friendly empty message."""
        if not self.entries:
            print("No content history yet. Generate some content first!")
            return []

        print(f"\n=== Content History ({len(self.entries)} item(s)) ===")
        for index, entry in enumerate(self.entries, start=1):
            print(f"\n[{index}] {entry['timestamp']} | Type: {entry['type']} | Topic: {entry['topic']}")
            print("-" * 50)
            print(entry["output"])
        print("=" * 50)
        return list(self.entries)

    def get_last_entry(self) -> dict[str, str] | None:
        """Return the most recent history entry, or None if history is empty."""
        if not self.entries:
            return None
        return dict(self.entries[-1])

    def save_history(self) -> bool:
        """Save all in-memory history entries to the JSON file."""
        try:
            self.filepath.parent.mkdir(parents=True, exist_ok=True)
            with self.filepath.open("w", encoding="utf-8") as file:
                json.dump(self.entries, file, indent=2, ensure_ascii=False)
            return True
        except OSError as exc:
            print(f"Warning: Could not save history to '{self.filepath.name}': {exc}")
            return False

    def load_history(self) -> list[dict[str, str]]:
        """Load saved history entries from JSON, handling missing or invalid files safely."""
        if not self.filepath.exists():
            self.entries = []
            return []

        try:
            raw_text = self.filepath.read_text(encoding="utf-8").strip()
            if not raw_text:
                self.entries = []
                return []
            data = json.loads(raw_text)
        except (OSError, json.JSONDecodeError):
            print(
                f"Warning: '{self.filepath.name}' contains invalid JSON or could not be read. "
                "Starting with an empty history."
            )
            self.entries = []
            return []

        if not isinstance(data, list):
            print(
                f"Warning: '{self.filepath.name}' must store a JSON list. "
                "Starting with an empty history."
            )
            self.entries = []
            return []

        valid_entries: list[dict[str, str]] = []
        for item in data:
            if isinstance(item, dict) and all(
                isinstance(item.get(key), str) and item.get(key, "").strip()
                for key in _REQUIRED_KEYS
            ):
                valid_entries.append({key: item[key] for key in _REQUIRED_KEYS})

        self.entries = valid_entries
        return list(self.entries)


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as tmp_dir:
        test_file = Path(tmp_dir) / "test_history.json"

        # 1. Empty history check
        history = ContentHistory(filepath=test_file)
        history.load_history()
        history.view_history()
        print("Last entry when empty:", history.get_last_entry())

        # 2. Add entries and save
        history.add_entry("caption", "Artificial Intelligence in Education", "AI helps students learn faster! #EdTech")
        history.add_entry("tweet", "Artificial Intelligence in Education", "AI tutors personalize learning for every student. #AI #EdTech")
        history.save_history()

        # 3. Reload into a brand-new ContentHistory instance (simulating restart)
        reloaded = ContentHistory(filepath=test_file)
        reloaded.load_history()
        reloaded.view_history()
        print("Last reloaded entry type:", reloaded.get_last_entry()["type"])
