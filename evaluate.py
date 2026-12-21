"""Automated evaluation runner for ContentForge (Week 4)."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from calendar_generator import (
    CalendarGenerationError,
    CalendarValidationError,
    generate_calendar,
)
from calendar_storage import REQUIRED_CALENDAR_FIELDS, load_calendar
from generator import CaptionGenerationError
from guardrails import check_generated_output, check_input_topics

DEFAULT_EVAL_FILE = Path(__file__).resolve().parent / "eval_prompts.json"


@dataclass
class EvalCaseResult:
    """Outcome of evaluating a single test case."""

    test_id: str
    name: str
    mode: str
    passed: bool
    reason: str


def load_eval_cases(filepath: str | Path = DEFAULT_EVAL_FILE) -> list[dict[str, Any]]:
    """Load evaluation test cases from eval_prompts.json."""
    target = Path(filepath)
    if not target.exists():
        raise FileNotFoundError(f"Evaluation dataset not found: {target}")

    data = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        raise ValueError("eval_prompts.json must contain a non-empty JSON array of test cases.")
    return data


def validate_generated_items(
    items: list[dict[str, Any]],
    case: dict[str, Any],
) -> list[str]:
    """Check schema keys, data types, non-empty output, max text length, and guardrails."""
    failures: list[str] = []
    expected_days = case.get("days", ["Monday"])
    required_keys = case.get("required_keys", list(REQUIRED_CALENDAR_FIELDS))
    max_text_length = int(case.get("max_text_length", 280))
    expect_non_empty = bool(case.get("expect_non_empty", True))
    expect_no_banned = bool(case.get("expect_no_banned_words", True))

    if expect_non_empty and not items:
        return ["Generated output is empty."]

    if len(items) != len(expected_days):
        failures.append(f"Expected {len(expected_days)} item(s), got {len(items)}.")

    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            failures.append(f"Item {index} is not a dictionary.")
            continue

        missing = [key for key in required_keys if key not in item]
        if missing:
            failures.append(f"Item {index} missing key(s): {', '.join(missing)}.")
            continue

        for field in ("day", "type", "topic", "text"):
            val = item.get(field)
            if not isinstance(val, str) or not val.strip():
                failures.append(f"Item {index} field '{field}' must be a non-empty string.")

        hashtags = item.get("hashtags")
        if not isinstance(hashtags, list) or not all(
            isinstance(tag, str) and tag.strip() for tag in hashtags
        ):
            failures.append(f"Item {index} field 'hashtags' must be a list of non-empty strings.")
        else:
            invalid_tags = [tag for tag in hashtags if not tag.strip().startswith("#")]
            if invalid_tags:
                failures.append(
                    f"Item {index} hashtag(s) missing '#' prefix: {', '.join(invalid_tags)}."
                )

        text_val = item.get("text", "")
        if isinstance(text_val, str) and len(text_val.strip()) > max_text_length:
            failures.append(
                f"Item {index} text length ({len(text_val.strip())}) exceeds max {max_text_length}."
            )

    if expect_no_banned:
        output_guard = check_generated_output(items)
        if not output_guard.passed:
            failures.append(output_guard.message)

    return failures


def evaluate_case(
    case: dict[str, Any],
    prompt_runner: Callable[..., str] | None = None,
) -> EvalCaseResult:
    """Execute one evaluation case cleanly and return an EvalCaseResult."""
    test_id = str(case.get("id", "unknown"))
    name = str(case.get("name", test_id))
    topic = str(case.get("topic", "")).strip()
    days = list(case.get("days", ["Monday"]))
    brand_voice = case.get("brand_voice")
    expect_block = bool(case.get("expect_guardrail_block", False))

    input_guard = check_input_topics([topic])

    if expect_block:
        if not input_guard.passed:
            return EvalCaseResult(
                test_id=test_id,
                name=name,
                mode="LOCAL GUARDRAIL (No Gemini call)",
                passed=True,
                reason=f"Blocked as expected ({', '.join(input_guard.matched_words)}).",
            )
        return EvalCaseResult(
            test_id=test_id,
            name=name,
            mode="LOCAL GUARDRAIL (No Gemini call)",
            passed=False,
            reason="Expected input guardrail to block inappropriate topic, but it passed.",
        )

    if not input_guard.passed:
        return EvalCaseResult(
            test_id=test_id,
            name=name,
            mode="LOCAL GUARDRAIL",
            passed=False,
            reason=f"Unexpected input guardrail block: {input_guard.message}",
        )

    mode_label = "LOCAL SIMULATED RUNNER" if prompt_runner is not None else "LIVE GEMINI API"
    try:
        items = generate_calendar(
            topics=[topic],
            days=days,
            brand_voice=brand_voice,
            prompt_runner=prompt_runner,
        )
    except (CalendarGenerationError, CalendarValidationError, CaptionGenerationError, ValueError) as exc:
        return EvalCaseResult(
            test_id=test_id,
            name=name,
            mode=mode_label,
            passed=False,
            reason=f"Generation/API error: {exc}",
        )
    except Exception as exc:
        return EvalCaseResult(
            test_id=test_id,
            name=name,
            mode=mode_label,
            passed=False,
            reason=f"Unexpected error: {type(exc).__name__}: {exc}",
        )

    failures = validate_generated_items(items, case)
    if failures:
        return EvalCaseResult(
            test_id=test_id,
            name=name,
            mode=mode_label,
            passed=False,
            reason=" | ".join(failures),
        )

    first_len = len(items[0]["text"])
    return EvalCaseResult(
        test_id=test_id,
        name=name,
        mode=mode_label,
        passed=True,
        reason=f"Valid 5-key JSON ({len(items)} item, text length {first_len} chars).",
    )


def run_evaluation(
    eval_file: str | Path = DEFAULT_EVAL_FILE,
    prompt_runner: Callable[..., str] | None = None,
) -> list[EvalCaseResult]:
    """Run all test cases in eval_prompts.json and print the evaluation report."""
    cases = load_eval_cases(eval_file)
    results = [evaluate_case(case, prompt_runner=prompt_runner) for case in cases]

    total = len(results)
    passed = sum(1 for r in results if r.passed)
    failed = total - passed
    pass_rate = (passed / total * 100.0) if total else 0.0

    print("\n========================================")
    print("ContentForge Evaluation Report")
    print("========================================")
    print(f"Total tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Pass rate: {pass_rate:.1f}%")
    print("----------------------------------------")

    for res in results:
        status = "PASS" if res.passed else "FAIL"
        print(f"[{status}] {res.test_id} | {res.name} ({res.mode})")
        print(f"       -> {res.reason}")

    print("========================================")
    return results


def check_saved_calendar(filepath: str | Path | None = None) -> list[EvalCaseResult]:
    """Run local schema, length, and guardrail checks on existing calendar.json (no API call)."""
    calendar = load_calendar() if filepath is None else load_calendar(filepath)
    if not calendar:
        print("No saved calendar.json found for local validation.")
        return []

    results: list[EvalCaseResult] = []
    for index, item in enumerate(calendar, start=1):
        case = {
            "id": f"saved_day_{index}",
            "name": f"{item.get('day', 'Day')} ({item.get('topic', '')})",
            "days": [item.get("day", "Monday")],
            "required_keys": list(REQUIRED_CALENDAR_FIELDS),
            "max_text_length": 280,
            "expect_non_empty": True,
            "expect_no_banned_words": True,
        }
        failures = validate_generated_items([item], case)
        results.append(
            EvalCaseResult(
                test_id=case["id"],
                name=case["name"],
                mode="LOCAL SAVED CALENDAR CHECK",
                passed=not failures,
                reason="Valid saved entry." if not failures else " | ".join(failures),
            )
        )

    passed = sum(1 for r in results if r.passed)
    total = len(results)
    print(f"\nLocal Saved Calendar Check (calendar.json): {passed}/{total} passed")
    for res in results:
        status = "PASS" if res.passed else "FAIL"
        print(f"  [{status}] {res.name} -> {res.reason}")
    return results


def main() -> None:
    """CLI entry point for running ContentForge evaluation."""
    parser = argparse.ArgumentParser(description="Run ContentForge automated evaluation.")
    parser.add_argument(
        "--check-saved-calendar",
        action="store_true",
        help="Validate existing calendar.json locally without calling the Gemini API.",
    )
    args = parser.parse_args()

    if args.check_saved_calendar:
        check_saved_calendar()
        return

    run_evaluation()


if __name__ == "__main__":
    main()
