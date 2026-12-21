"""ContentForge – Modern Green SaaS Streamlit Application (Week 4 Redesign)."""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

import config
import prompts
from calendar_generator import (
    CalendarGenerationError,
    CalendarValidationError,
    generate_calendar,
    regenerate_day,
)
from calendar_storage import (
    DEFAULT_CALENDAR_FILE,
    is_valid_calendar_item,
    load_calendar,
    save_calendar,
)
from evaluate import (
    DEFAULT_EVAL_FILE,
    EvalCaseResult,
    check_saved_calendar,
    evaluate_case,
    load_eval_cases,
)
from generator import (
    CaptionGenerationError,
    generate_blog_outline,
    generate_caption,
    generate_tweet,
)
from guardrails import (
    DEFAULT_BANNED_WORDS,
    GUARDRAIL_LIMITATION_NOTE,
    GuardrailResult,
    check_generated_output,
    check_input_topics,
)
from history import DEFAULT_HISTORY_FILE, ContentHistory

# ---------------------------------------------------------------------------
# Page Configuration & Design System Tokens
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="ContentForge – AI Content Calendar Planner",
    page_icon=":material/eco:",
    layout="wide",
    initial_sidebar_state="expanded",
)

PALETTE: dict[str, str] = {
    "primary": "#25834D",
    "dark_green": "#19683B",
    "light_green": "#EAF5ED",
    "background": "#F7F9F7",
    "surface": "#FFFFFF",
    "text_primary": "#19251D",
    "text_secondary": "#66736A",
    "border": "#E6ECE7",
    "success": "#25834D",
    "warning": "#D99B32",
    "error": "#D9534F",
}

NAV_PAGES: tuple[tuple[str, str], ...] = (
    ("Overview", ":material/dashboard:"),
    ("Content Calendar", ":material/calendar_month:"),
    ("Generate Content", ":material/auto_awesome:"),
    ("Content History", ":material/history:"),
    ("Guardrails", ":material/shield:"),
    ("Evaluation", ":material/fact_check:"),
    ("Settings", ":material/settings:"),
)

CONTENT_TYPE_LABELS: dict[str, str] = {
    "Mixed content": "mixed",
    "Caption": "caption",
    "Tweet": "tweet",
    "Blog outline": "blog_outline",
}

_SAAS_CSS = f"""
<style>
    :root {{
        --cf-primary: {PALETTE["primary"]};
        --cf-dark: {PALETTE["dark_green"]};
        --cf-light: {PALETTE["light_green"]};
        --cf-bg: {PALETTE["background"]};
        --cf-surface: {PALETTE["surface"]};
        --cf-text: {PALETTE["text_primary"]};
        --cf-muted: {PALETTE["text_secondary"]};
        --cf-border: {PALETTE["border"]};
        --cf-warning: {PALETTE["warning"]};
        --cf-error: {PALETTE["error"]};
    }}

    /* Global Canvas & Typography */
    .stApp {{
        background-color: var(--cf-bg);
        color: var(--cf-text);
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    }}

    [data-testid="stHeader"] {{
        background-color: rgba(247, 249, 247, 0.85);
        backdrop-filter: blur(8px);
    }}

    .block-container {{
        padding-top: 1.75rem;
        padding-bottom: 2.5rem;
        max-width: 1220px;
    }}

    h1, h2, h3, h4 {{
        color: var(--cf-text);
        letter-spacing: -0.02em;
    }}

    /* Sidebar Surface & Navigation */
    section[data-testid="stSidebar"] {{
        background-color: var(--cf-surface);
        border-right: 1px solid var(--cf-border);
    }}

    section[data-testid="stSidebar"] .block-container {{
        padding-top: 1.25rem;
        padding-bottom: 1.25rem;
    }}

    section[data-testid="stSidebar"] button[kind="primary"],
    section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {{
        background-color: var(--cf-light) !important;
        color: var(--cf-dark) !important;
        border: 1px solid #CFE3D5 !important;
        border-left: 4px solid var(--cf-primary) !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        justify-content: flex-start !important;
        box-shadow: none !important;
        transition: all 0.15s ease;
    }}

    section[data-testid="stSidebar"] button[kind="primary"]:hover,
    section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"]:hover {{
        background-color: #DFEFE4 !important;
        color: var(--cf-dark) !important;
    }}

    section[data-testid="stSidebar"] button[kind="secondary"],
    section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] {{
        background-color: transparent !important;
        color: var(--cf-text) !important;
        border: 1px solid transparent !important;
        border-radius: 10px !important;
        font-weight: 500 !important;
        justify-content: flex-start !important;
        box-shadow: none !important;
        transition: all 0.15s ease;
    }}

    section[data-testid="stSidebar"] button[kind="secondary"]:hover,
    section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:hover {{
        background-color: #F3F7F4 !important;
        border-color: var(--cf-border) !important;
        color: var(--cf-primary) !important;
    }}

    /* Main Workspace Buttons */
    [data-testid="stAppViewContainer"] .stMain button[kind="primary"],
    [data-testid="stAppViewContainer"] .stMain button[data-testid="stBaseButton-primary"],
    [data-testid="stFormSubmitButton"] button {{
        background-color: var(--cf-primary) !important;
        color: #FFFFFF !important;
        border: 1px solid var(--cf-primary) !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        box-shadow: 0 1px 2px rgba(25, 37, 29, 0.08) !important;
        transition: all 0.15s ease;
    }}

    [data-testid="stAppViewContainer"] .stMain button[kind="primary"]:hover,
    [data-testid="stAppViewContainer"] .stMain button[data-testid="stBaseButton-primary"]:hover,
    [data-testid="stFormSubmitButton"] button:hover {{
        background-color: var(--cf-dark) !important;
        border-color: var(--cf-dark) !important;
    }}

    [data-testid="stAppViewContainer"] .stMain button[kind="secondary"],
    [data-testid="stAppViewContainer"] .stMain button[data-testid="stBaseButton-secondary"],
    [data-testid="stDownloadButton"] button {{
        background-color: var(--cf-surface) !important;
        color: var(--cf-text) !important;
        border: 1px solid var(--cf-border) !important;
        border-radius: 10px !important;
        font-weight: 500 !important;
        box-shadow: 0 1px 2px rgba(25, 37, 29, 0.04) !important;
        transition: all 0.15s ease;
    }}

    [data-testid="stAppViewContainer"] .stMain button[kind="secondary"]:hover,
    [data-testid="stAppViewContainer"] .stMain button[data-testid="stBaseButton-secondary"]:hover,
    [data-testid="stDownloadButton"] button:hover {{
        background-color: var(--cf-light) !important;
        border-color: #B7D7C2 !important;
        color: var(--cf-dark) !important;
    }}

    /* Cards, Containers & Metrics */
    div[data-testid="stMetric"] {{
        background-color: var(--cf-surface);
        border: 1px solid var(--cf-border);
        border-radius: 12px;
        padding: 16px 18px;
        box-shadow: 0 1px 3px rgba(25, 37, 29, 0.04);
        transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }}

    div[data-testid="stMetric"]:hover {{
        border-color: #C4DDD0;
        box-shadow: 0 4px 12px rgba(25, 37, 29, 0.05);
    }}

    div[data-testid="stMetric"] label {{
        color: var(--cf-muted) !important;
        font-size: 0.85rem !important;
        font-weight: 600 !important;
    }}

    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {{
        color: var(--cf-text) !important;
        font-weight: 700 !important;
    }}

    div[data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: var(--cf-surface);
        border: 1px solid var(--cf-border) !important;
        border-radius: 12px !important;
        box-shadow: 0 1px 3px rgba(25, 37, 29, 0.04);
    }}

    /* Tabs, Progress, Expanders & Inputs */
    button[data-baseweb="tab"][aria-selected="true"] {{
        color: var(--cf-primary) !important;
        font-weight: 600 !important;
    }}

    div[data-baseweb="tab-highlight"] {{
        background-color: var(--cf-primary) !important;
    }}

    div[data-testid="stProgress"] > div > div > div {{
        background-color: var(--cf-primary) !important;
    }}

    div[data-testid="stExpander"] {{
        background-color: var(--cf-surface);
        border: 1px solid var(--cf-border) !important;
        border-radius: 12px !important;
    }}

    /* Reusable Custom SaaS HTML Classes */
    .cf-brand-box {{
        display: flex;
        align-items: center;
        gap: 11px;
        padding: 4px 4px 14px 4px;
        border-bottom: 1px solid var(--cf-border);
        margin-bottom: 14px;
    }}

    .cf-brand-icon {{
        width: 38px;
        height: 38px;
        border-radius: 10px;
        background-color: var(--cf-light);
        border: 1px solid #C9E3D2;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }}

    .cf-brand-name {{
        font-size: 1.05rem;
        font-weight: 700;
        color: var(--cf-text);
        line-height: 1.2;
    }}

    .cf-brand-sub {{
        font-size: 0.76rem;
        color: var(--cf-muted);
    }}

    .cf-page-head {{
        background-color: var(--cf-surface);
        border: 1px solid var(--cf-border);
        border-radius: 14px;
        padding: 20px 24px;
        margin-bottom: 16px;
        box-shadow: 0 1px 3px rgba(25, 37, 29, 0.04);
    }}

    .cf-page-eyebrow {{
        display: inline-block;
        font-size: 0.74rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: var(--cf-primary);
        background-color: var(--cf-light);
        padding: 3px 10px;
        border-radius: 999px;
        margin-bottom: 8px;
    }}

    .cf-page-title {{
        font-size: 1.75rem;
        font-weight: 700;
        color: var(--cf-text);
        margin: 0 0 4px 0;
        line-height: 1.25;
    }}

    .cf-page-subtitle {{
        font-size: 0.96rem;
        color: var(--cf-muted);
        margin: 0;
    }}

    .cf-card {{
        background-color: var(--cf-surface);
        border: 1px solid var(--cf-border);
        border-radius: 12px;
        padding: 16px 18px;
        margin-bottom: 10px;
        box-shadow: 0 1px 3px rgba(25, 37, 29, 0.04);
    }}

    .cf-badge {{
        display: inline-block;
        font-size: 0.75rem;
        font-weight: 600;
        padding: 3px 10px;
        border-radius: 999px;
        line-height: 1.4;
    }}

    .cf-badge-success {{
        background-color: var(--cf-light);
        color: var(--cf-dark);
        border: 1px solid #C5E1CF;
    }}

    .cf-badge-warning {{
        background-color: #FDF5E6;
        color: #9A6B16;
        border: 1px solid #F0D9AC;
    }}

    .cf-badge-error {{
        background-color: #FDECEC;
        color: #B43734;
        border: 1px solid #F5C2C0;
    }}

    .cf-badge-neutral {{
        background-color: #F2F5F3;
        color: var(--cf-muted);
        border: 1px solid var(--cf-border);
    }}

    .cf-chip {{
        display: inline-block;
        font-size: 0.78rem;
        font-weight: 500;
        color: var(--cf-text);
        background-color: #F3F6F4;
        border: 1px solid var(--cf-border);
        border-radius: 8px;
        padding: 4px 10px;
        margin: 3px 6px 3px 0;
    }}

    .cf-sidebar-footer {{
        background-color: #F7FAF8;
        border: 1px solid var(--cf-border);
        border-radius: 12px;
        padding: 12px 14px;
        margin-top: 12px;
        font-size: 0.82rem;
    }}

    .cf-activity-row {{
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 12px;
        padding: 10px 0;
        border-bottom: 1px solid var(--cf-border);
    }}

    .cf-activity-row:last-child {{
        border-bottom: none;
        padding-bottom: 0;
    }}
</style>
"""


# ---------------------------------------------------------------------------
# Pure Helper Functions (Data Conversion, Formatting & State)
# ---------------------------------------------------------------------------

def parse_topics_input(raw_text: str) -> list[str]:
    """Parse multiline or comma-separated topic inputs into a clean list."""
    if not isinstance(raw_text, str) or not raw_text.strip():
        return []
    parts = re.split(r"[\n,]+", raw_text)
    return [part.strip() for part in parts if part.strip()]


def parse_hashtags_cell(raw_value: Any) -> list[str]:
    """Normalize hashtags from edited DataFrame cells into '#Tag' strings."""
    if isinstance(raw_value, list):
        tokens = [str(item).strip() for item in raw_value if str(item).strip()]
    elif isinstance(raw_value, str):
        tokens = [token.strip() for token in re.split(r"[\s,]+", raw_value) if token.strip()]
    else:
        tokens = []

    normalized: list[str] = []
    for token in tokens:
        clean = token if token.startswith("#") else f"#{token}"
        if clean != "#" and clean not in normalized:
            normalized.append(clean)
    return normalized


def calendar_to_dataframe(calendar: list[dict[str, Any]]) -> pd.DataFrame:
    """Convert a list of calendar dictionaries into a DataFrame for editing or display."""
    rows = [
        {
            "Day": item.get("day", ""),
            "Type": item.get("type", ""),
            "Topic": item.get("topic", ""),
            "Generated Text": item.get("text", ""),
            "Hashtags": ", ".join(item.get("hashtags", [])),
        }
        for item in calendar
    ]
    return pd.DataFrame(rows, columns=["Day", "Type", "Topic", "Generated Text", "Hashtags"])


def dataframe_to_calendar(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Convert an edited DataFrame back into the validated 5-key calendar schema."""
    calendar_list: list[dict[str, Any]] = []
    for idx, row in df.iterrows():
        day = str(row.get("Day", "")).strip()
        content_type = str(row.get("Type", "")).strip()
        topic = str(row.get("Topic", "")).strip()
        text = str(row.get("Generated Text", "")).strip()
        hashtags = parse_hashtags_cell(row.get("Hashtags", ""))

        item = {
            "day": day,
            "type": content_type,
            "topic": topic,
            "text": text,
            "hashtags": hashtags,
        }
        if not is_valid_calendar_item(item):
            raise ValueError(
                f"Row {idx + 1} ({day or 'Unknown'}) is incomplete. "
                "Day, Type, Topic, and Generated Text must be non-empty."
            )
        calendar_list.append(item)
    return calendar_list


def format_calendar_as_text(calendar: list[dict[str, Any]]) -> str:
    """Format a validated calendar list into a readable plain-text download."""
    lines = ["ContentForge – Weekly Content Calendar", "=" * 44, ""]
    for item in calendar:
        hashtags_str = " ".join(item.get("hashtags", []))
        lines.extend(
            [
                f"{item['day']} ({item['type'].upper()}) – {item['topic']}",
                item["text"],
                f"Hashtags: {hashtags_str}" if hashtags_str else "Hashtags: None",
                "-" * 44,
            ]
        )
    return "\n".join(lines)


def _get_gemini_status() -> tuple[bool, str, str]:
    """Safely check Gemini key and model configuration without exposing secrets."""
    model_name = config.DEFAULT_GEMINI_MODEL
    try:
        model_name = config.get_model_name(config.DEFAULT_PROVIDER)
    except config.ConfigurationError:
        pass

    try:
        config.get_api_key(config.DEFAULT_PROVIDER)
        return True, model_name, "Gemini API key configured"
    except config.ConfigurationError as exc:
        return False, model_name, str(exc)


def _load_history_entries() -> list[dict[str, str]]:
    """Load saved Week 2 history entries via ContentHistory safely."""
    history = ContentHistory()
    return history.load_history()


def _init_session_state() -> None:
    """Initialize all Streamlit session state defaults safely."""
    defaults: dict[str, Any] = {
        "current_page": "Overview",
        "calendar": load_calendar(),
        "history_entries": _load_history_entries(),
        "calendar_flagged": False,
        "flagged_reason": "",
        "last_generation_params": None,
        "topics_text": "\n".join(prompts.SAMPLE_WEEKLY_TOPICS),
        "brand_voice": prompts.DEFAULT_BRAND_VOICE,
        "default_num_days": 7,
        "editor_version": 0,
        "banned_words": list(DEFAULT_BANNED_WORDS),
        "last_input_guardrail": None,
        "eval_results": None,
        "saved_eval_results": None,
        "last_single_output": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _navigate_to(page_name: str) -> None:
    """Switch the active page and trigger a clean Streamlit rerun."""
    st.session_state.current_page = page_name
    st.rerun()


# ---------------------------------------------------------------------------
# UI Rendering Helpers (Badges, Headers, Cards)
# ---------------------------------------------------------------------------

def _badge_html(label: str, variant: str = "neutral") -> str:
    """Render an escaped semantic status pill badge."""
    safe_label = html.escape(label)
    safe_variant = variant if variant in ("success", "warning", "error", "neutral") else "neutral"
    return f'<span class="cf-badge cf-badge-{safe_variant}">{safe_label}</span>'


def _render_page_header(eyebrow: str, title: str, subtitle: str) -> None:
    """Render a consistent SaaS page header banner."""
    st.markdown(
        f"""
        <div class="cf-page-head">
            <span class="cf-page-eyebrow">{html.escape(eyebrow)}</span>
            <h1 class="cf-page-title">{html.escape(title)}</h1>
            <p class="cf-page-subtitle">{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _active_banned_words() -> list[str]:
    """Return the currently configured guardrail keywords from session state."""
    return list(st.session_state.get("banned_words", DEFAULT_BANNED_WORDS))


def _run_calendar_generation(
    topics: list[str],
    num_days: int,
    brand_voice: str,
    content_type_label: str = "Mixed content",
) -> bool:
    """Validate inputs, invoke Gemini calendar generation, enforce guardrails, and save."""
    if not topics:
        st.error("Please enter at least one topic before generating a calendar.")
        return False

    banned = _active_banned_words()
    input_guard = check_input_topics(topics, banned_words=banned)
    st.session_state.last_input_guardrail = input_guard
    if not input_guard.passed:
        st.warning(input_guard.message)
        return False

    selected_days = list(prompts.DEFAULT_CALENDAR_DAYS[:num_days])
    backend_content_type = CONTENT_TYPE_LABELS.get(content_type_label, "mixed")
    st.session_state.last_generation_params = {
        "topics": topics,
        "num_days": num_days,
        "brand_voice": brand_voice,
        "content_type_label": content_type_label,
    }

    with st.spinner("Generating structured JSON content calendar with Gemini..."):
        try:
            generated = generate_calendar(
                topics=topics,
                days=selected_days,
                brand_voice=brand_voice,
                content_type=backend_content_type,
            )
        except (
            CalendarGenerationError,
            CalendarValidationError,
            CaptionGenerationError,
            ValueError,
        ) as exc:
            st.error(f"Could not generate calendar: {exc}")
            return False

    output_guard = check_generated_output(generated, banned_words=banned)
    if not output_guard.passed:
        st.session_state.calendar_flagged = True
        st.session_state.flagged_reason = output_guard.message
        st.error(output_guard.message)
        return False

    st.session_state.calendar_flagged = False
    st.session_state.flagged_reason = ""
    saved = save_calendar(generated)
    st.session_state.calendar = generated
    st.session_state.editor_version += 1
    if saved:
        st.success(
            f"Generated and saved a {len(generated)}-day calendar ({content_type_label}, '{brand_voice}')."
        )
    else:
        st.warning("Generated calendar in memory, but could not write calendar.json.")
    return True


# ---------------------------------------------------------------------------
# Sidebar Navigation
# ---------------------------------------------------------------------------

def _render_sidebar() -> str:
    """Render the professional SaaS left sidebar with logo, navigation, and app status."""
    with st.sidebar:
        st.markdown(
            """
            <div class="cf-brand-box">
                <div class="cf-brand-icon">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#25834D" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                        <rect x="3" y="4" width="18" height="18" rx="3" ry="3"></rect>
                        <line x1="16" y1="2" x2="16" y2="6"></line>
                        <line x1="8" y1="2" x2="8" y2="6"></line>
                        <line x1="3" y1="10" x2="21" y2="10"></line>
                        <path d="M9 16l2 2 4-4"></path>
                    </svg>
                </div>
                <div>
                    <div class="cf-brand-name">ContentForge</div>
                    <div class="cf-brand-sub">AI Content Planner</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.caption("WORKSPACE")
        active_page = st.session_state.current_page
        for page_name, icon_name in NAV_PAGES:
            is_active = page_name == active_page
            if st.button(
                page_name,
                key=f"nav_{page_name}",
                icon=icon_name,
                type="primary" if is_active else "secondary",
                width="stretch",
            ):
                if not is_active:
                    _navigate_to(page_name)

        is_configured, model_name, _ = _get_gemini_status()
        calendar_count = len(st.session_state.calendar)
        api_badge = (
            _badge_html("Gemini Connected", "success")
            if is_configured
            else _badge_html("API Key Needed", "warning")
        )
        guard_badge = (
            _badge_html("Guardrails Flagged", "error")
            if st.session_state.calendar_flagged
            else _badge_html("Guardrails Active", "success")
        )

        st.markdown(
            f"""
            <div class="cf-sidebar-footer">
                <div style="font-weight: 600; color: #19251D; margin-bottom: 8px;">
                    Application Status
                </div>
                <div style="margin-bottom: 6px;">{api_badge}</div>
                <div style="margin-bottom: 8px;">{guard_badge}</div>
                <div style="color: #66736A; font-size: 0.76rem; line-height: 1.45;">
                    Model: <strong>{html.escape(model_name)}</strong><br/>
                    Planned days: <strong>{calendar_count}</strong>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    return st.session_state.current_page


# ---------------------------------------------------------------------------
# Page 1: Overview Dashboard
# ---------------------------------------------------------------------------

def _render_overview_page() -> None:
    """Render the SaaS Overview landing dashboard using actual project data."""
    calendar: list[dict[str, Any]] = st.session_state.calendar
    history_entries: list[dict[str, str]] = st.session_state.history_entries
    banned = _active_banned_words()

    head_col1, head_col2 = st.columns([3.5, 1.3], vertical_alignment="center")
    with head_col1:
        st.markdown(
            """
            <div class="cf-page-head" style="margin-bottom: 8px;">
                <span class="cf-page-eyebrow">Workspace Overview</span>
                <h1 class="cf-page-title">Good afternoon!</h1>
                <p class="cf-page-subtitle">
                    Plan smarter. Create better. Manage your AI-powered content calendar.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with head_col2:
        if st.button(
            "Create New Calendar",
            key="overview_create_btn",
            icon=":material/add_circle:",
            type="primary",
            width="stretch",
        ):
            _navigate_to("Generate Content")

    unique_topics = {
        *(item.get("topic", "").strip() for item in calendar if item.get("topic")),
        *(entry.get("topic", "").strip() for entry in history_entries if entry.get("topic")),
    }
    if calendar:
        out_guard = check_generated_output(calendar, banned_words=banned)
        if out_guard.passed and not st.session_state.calendar_flagged:
            guard_value = "Safe"
            guard_delta = f"{len(banned)} rules active"
        else:
            guard_value = "Flagged"
            guard_delta = "-Action needed"
    else:
        guard_value = "Ready"
        guard_delta = f"{len(banned)} rules active"

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.metric(
            label="Total Planned Posts",
            value=len(calendar),
            delta="calendar.json" if calendar else "Empty",
            delta_color="normal" if calendar else "off",
        )
    with m2:
        st.metric(
            label="Generated Content",
            value=len(history_entries),
            delta="history.json" if history_entries else "Empty",
            delta_color="normal" if history_entries else "off",
        )
    with m3:
        st.metric(
            label="Unique Topics",
            value=len(unique_topics),
            delta=f"{len({i.get('topic') for i in calendar})} in calendar",
            delta_color="normal" if unique_topics else "off",
        )
    with m4:
        st.metric(
            label="Guardrail Status",
            value=guard_value,
            delta=guard_delta,
            delta_color="normal" if guard_value in ("Safe", "Ready") else "inverse",
        )

    st.write("")
    left_col, right_col = st.columns([1.45, 1.0], gap="large")

    with left_col:
        with st.container(border=True):
            st.subheader("Recent Activity")
            st.caption("Latest generated items recorded in history.json.")

            if not history_entries:
                st.info(
                    "No content history entries yet. Use Generate Content or the CLI to create captions, tweets, or blog outlines."
                )
            else:
                recent = list(reversed(history_entries[-5:]))
                rows_html = []
                for entry in recent:
                    safe_topic = html.escape(entry.get("topic", "Untitled"))
                    safe_type = html.escape(entry.get("type", "post"))
                    safe_time = html.escape(entry.get("timestamp", ""))
                    raw_out = entry.get("output", "").replace("\n", " ").strip()
                    snippet = raw_out[:95] + ("..." if len(raw_out) > 95 else "")
                    safe_snippet = html.escape(snippet)
                    rows_html.append(
                        f"""
                        <div class="cf-activity-row">
                            <div>
                                <div style="font-weight: 600; color: #19251D; font-size: 0.92rem;">
                                    {safe_topic}
                                </div>
                                <div style="color: #66736A; font-size: 0.82rem; margin-top: 2px;">
                                    {safe_snippet}
                                </div>
                            </div>
                            <div style="text-align: right; flex-shrink: 0;">
                                {_badge_html(safe_type, "success")}
                                <div style="color: #66736A; font-size: 0.74rem; margin-top: 4px;">
                                    {safe_time}
                                </div>
                            </div>
                        </div>
                        """
                    )
                st.markdown("".join(rows_html), unsafe_allow_html=True)

    with right_col:
        with st.container(border=True):
            st.subheader("Quick Actions")
            st.caption("Jump directly to common workflows.")

            if st.button(
                "Generate a new calendar",
                key="qa_generate",
                icon=":material/auto_awesome:",
                type="primary",
                width="stretch",
            ):
                _navigate_to("Generate Content")
            if st.button(
                "View existing calendar",
                key="qa_calendar",
                icon=":material/calendar_month:",
                type="secondary",
                width="stretch",
            ):
                _navigate_to("Content Calendar")
            if st.button(
                "Review content history",
                key="qa_history",
                icon=":material/history:",
                type="secondary",
                width="stretch",
            ):
                _navigate_to("Content History")
            if st.button(
                "Check evaluation results",
                key="qa_eval",
                icon=":material/fact_check:",
                type="secondary",
                width="stretch",
            ):
                _navigate_to("Evaluation")

    st.write("")
    with st.container(border=True):
        prev_h1, prev_h2 = st.columns([3, 1], vertical_alignment="center")
        with prev_h1:
            st.subheader("Calendar Preview")
            st.caption("Current weekly schedule loaded from calendar.json.")
        with prev_h2:
            if st.button(
                "Open Editor",
                key="overview_open_editor",
                icon=":material/edit_calendar:",
                width="stretch",
            ):
                _navigate_to("Content Calendar")

        if not calendar:
            st.info(
                "No weekly content calendar saved yet. Click 'Create New Calendar' to generate one."
            )
        else:
            preview_df = calendar_to_dataframe(calendar)
            st.dataframe(preview_df, width="stretch", hide_index=True)


# ---------------------------------------------------------------------------
# Page 2: Content Calendar
# ---------------------------------------------------------------------------

def _render_calendar_page() -> None:
    """Render the editable Content Calendar, download controls, and day regeneration."""
    _render_page_header(
        "Calendar Workspace",
        "Content Calendar",
        "Edit posts inline, validate safety guardrails, regenerate single days, and export JSON.",
    )

    calendar: list[dict[str, Any]] = st.session_state.calendar
    banned = _active_banned_words()

    if st.session_state.calendar_flagged:
        st.error(st.session_state.flagged_reason)

    if not calendar:
        with st.container(border=True):
            st.info("No saved calendar found in calendar.json yet.")
            col_empty_1, col_empty_2 = st.columns(2)
            with col_empty_1:
                if st.button(
                    "Generate New Calendar",
                    key="empty_cal_gen",
                    icon=":material/auto_awesome:",
                    type="primary",
                    width="stretch",
                ):
                    _navigate_to("Generate Content")
            with col_empty_2:
                if st.button(
                    "Refresh from calendar.json",
                    key="empty_cal_refresh",
                    icon=":material/refresh:",
                    width="stretch",
                ):
                    st.session_state.calendar = load_calendar()
                    st.session_state.editor_version += 1
                    st.rerun()
        return

    df = calendar_to_dataframe(calendar)
    with st.container(border=True):
        st.subheader("Weekly Schedule Editor")
        st.caption("Double-click any cell in Type, Topic, Generated Text, or Hashtags to edit.")

        edited_df = st.data_editor(
            df,
            key=f"calendar_editor_{st.session_state.editor_version}",
            width="stretch",
            hide_index=True,
            num_rows="fixed",
            disabled=["Day"],
            column_config={
                "Day": st.column_config.TextColumn("Day", width="small"),
                "Type": st.column_config.SelectboxColumn(
                    "Content Type",
                    options=["caption", "tweet", "post", "blog_outline"],
                    required=True,
                    width="small",
                ),
                "Topic": st.column_config.TextColumn("Topic", width="medium"),
                "Generated Text": st.column_config.TextColumn("Generated Text", width="large"),
                "Hashtags": st.column_config.TextColumn(
                    "Hashtags (comma-separated)",
                    width="medium",
                ),
            },
        )

        # Evaluate export eligibility against current saved calendar
        export_guard = check_generated_output(st.session_state.calendar, banned_words=banned)
        all_valid = all(is_valid_calendar_item(item) for item in st.session_state.calendar)
        can_export = bool(
            not st.session_state.calendar_flagged and all_valid and export_guard.passed
        )

        act1, act2, act3, act4 = st.columns(4)
        with act1:
            if st.button(
                "Save Changes",
                key="cal_save_btn",
                icon=":material/save:",
                type="primary",
                width="stretch",
            ):
                try:
                    updated_calendar = dataframe_to_calendar(edited_df)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    guard = check_generated_output(updated_calendar, banned_words=banned)
                    if not guard.passed:
                        st.session_state.calendar_flagged = True
                        st.session_state.flagged_reason = guard.message
                        st.error(guard.message)
                    else:
                        st.session_state.calendar_flagged = False
                        st.session_state.flagged_reason = ""
                        if save_calendar(updated_calendar):
                            st.session_state.calendar = updated_calendar
                            st.session_state.editor_version += 1
                            st.success("Changes validated and saved to calendar.json!")
                            st.rerun()
        with act2:
            if can_export:
                json_payload = json.dumps(st.session_state.calendar, indent=2, ensure_ascii=False)
                st.download_button(
                    label="Download JSON",
                    data=json_payload,
                    file_name="calendar.json",
                    mime="application/json",
                    icon=":material/download:",
                    width="stretch",
                )
            else:
                st.button(
                    "Download JSON",
                    key="dl_disabled_json",
                    disabled=True,
                    width="stretch",
                )
        with act3:
            if can_export:
                txt_payload = format_calendar_as_text(st.session_state.calendar)
                st.download_button(
                    label="Download .txt",
                    data=txt_payload,
                    file_name="content_calendar.txt",
                    mime="text/plain",
                    icon=":material/description:",
                    width="stretch",
                )
            else:
                st.button(
                    "Download .txt",
                    key="dl_disabled_txt",
                    disabled=True,
                    width="stretch",
                )
        with act4:
            if st.button(
                "Refresh Calendar",
                key="cal_refresh_btn",
                icon=":material/refresh:",
                width="stretch",
            ):
                st.session_state.calendar = load_calendar()
                st.session_state.calendar_flagged = False
                st.session_state.flagged_reason = ""
                st.session_state.editor_version += 1
                st.success("Reloaded latest calendar from calendar.json.")
                st.rerun()

        if not can_export:
            st.warning(
                "Exports are paused until all calendar rows pass schema validation and safety guardrails."
            )

    st.write("")
    st.subheader("Regenerate Individual Day")
    st.caption(
        "Update a single day's post with an optional instruction while keeping every other day unchanged."
    )

    for idx, item in enumerate(st.session_state.calendar):
        day_name = item["day"]
        with st.container(border=True):
            c1, c2, c3 = st.columns([3.8, 2.2, 1.4], vertical_alignment="center")
            with c1:
                tags_line = " ".join(item.get("hashtags", []))
                st.markdown(
                    f"**{html.escape(day_name)}** &nbsp; {_badge_html(item['type'], 'success')} "
                    f"&nbsp; <span style='color:#66736A; font-size:0.88rem;'>{html.escape(item['topic'])}</span>",
                    unsafe_allow_html=True,
                )
                st.write(item["text"])
                if tags_line:
                    st.caption(tags_line)
            with c2:
                tweak = st.text_input(
                    f"Instruction for {day_name}",
                    placeholder="Optional tweak (e.g., Make it shorter)",
                    key=f"cal_tweak_{day_name}_{idx}",
                    label_visibility="collapsed",
                )
            with c3:
                if st.button(
                    f"Regenerate {day_name}",
                    key=f"cal_regen_{day_name}_{idx}",
                    icon=":material/autorenew:",
                    width="stretch",
                ):
                    with st.spinner(f"Regenerating {day_name}..."):
                        try:
                            updated = regenerate_day(
                                day=day_name,
                                instruction=tweak,
                                brand_voice=st.session_state.brand_voice,
                                calendar=st.session_state.calendar,
                                save=False,
                            )
                        except (
                            CalendarGenerationError,
                            CalendarValidationError,
                            CaptionGenerationError,
                            ValueError,
                        ) as exc:
                            st.error(f"Could not regenerate {day_name}: {exc}")
                        else:
                            updated_item = updated[idx]
                            day_guard = check_generated_output(
                                [updated_item],
                                banned_words=banned,
                            )
                            if not day_guard.passed:
                                st.error(
                                    f"Regenerated content for {day_name} was flagged by guardrails and not saved: "
                                    f"{day_guard.message}"
                                )
                            else:
                                save_calendar(updated)
                                st.session_state.calendar = updated
                                st.session_state.calendar_flagged = False
                                st.session_state.editor_version += 1
                                st.success(f"Updated {day_name} while preserving other days.")
                                st.rerun()


# ---------------------------------------------------------------------------
# Page 3: Generate Content
# ---------------------------------------------------------------------------

def _render_generate_page() -> None:
    """Render the form-based Weekly Calendar generator and Single Content Studio."""
    _render_page_header(
        "AI Content Studio",
        "Generate Content",
        "Create a validated multi-day content calendar or individual posts powered by Google Gemini.",
    )

    tab_calendar, tab_single = st.tabs(["Weekly Content Calendar", "Single Post Studio (Week 1 & 2)"])

    with tab_calendar:
        top_c1, top_c2 = st.columns([3.2, 1.1], vertical_alignment="center")
        with top_c1:
            st.caption("Enter one topic per line, choose your schedule length, brand voice, and format.")
        with top_c2:
            if st.button(
                "Load Sample AI Topics",
                key="gen_load_samples",
                icon=":material/playlist_add:",
                width="stretch",
            ):
                st.session_state.topics_text = "\n".join(prompts.SAMPLE_WEEKLY_TOPICS)
                st.rerun()

        with st.form("saas_generate_calendar_form"):
            raw_topics = st.text_area(
                "Topics (one topic per line)",
                value=st.session_state.topics_text,
                height=155,
                help="Enter 1 to 7 topics. Topics cycle cleanly if fewer than the selected days.",
            )

            col_days, col_voice, col_type = st.columns(3)
            with col_days:
                num_days = int(
                    st.number_input(
                        "Number of Days",
                        min_value=1,
                        max_value=7,
                        value=int(st.session_state.default_num_days),
                        step=1,
                    )
                )
            with col_voice:
                voice_options = list(prompts.BRAND_VOICES.keys())
                voice_index = (
                    voice_options.index(st.session_state.brand_voice)
                    if st.session_state.brand_voice in voice_options
                    else 0
                )
                brand_voice = st.selectbox(
                    "Brand Voice",
                    options=voice_options,
                    index=voice_index,
                )
            with col_type:
                content_type_label = st.selectbox(
                    "Content Type",
                    options=list(CONTENT_TYPE_LABELS.keys()),
                    index=0,
                )

            st.caption(f"Voice style: {prompts.BRAND_VOICES[brand_voice]}")
            submitted = st.form_submit_button(
                "Generate Content Calendar",
                type="primary",
                width="stretch",
            )

        if submitted:
            st.session_state.topics_text = raw_topics
            st.session_state.brand_voice = brand_voice
            parsed_topics = parse_topics_input(raw_topics)
            _run_calendar_generation(
                topics=parsed_topics,
                num_days=num_days,
                brand_voice=brand_voice,
                content_type_label=content_type_label,
            )

        if st.session_state.calendar_flagged:
            st.error(st.session_state.flagged_reason)
            if st.session_state.last_generation_params and st.button(
                "Retry Safe Generation",
                key="gen_retry_safe",
                icon=":material/autorenew:",
            ):
                p = st.session_state.last_generation_params
                _run_calendar_generation(
                    p["topics"],
                    p["num_days"],
                    p["brand_voice"],
                    p["content_type_label"],
                )

        if st.session_state.calendar:
            st.write("")
            with st.container(border=True):
                p1, p2 = st.columns([3, 1], vertical_alignment="center")
                with p1:
                    st.subheader("Generated Calendar Preview")
                    st.caption(
                        f"Showing {len(st.session_state.calendar)} planned day(s) saved in calendar.json."
                    )
                with p2:
                    if st.button(
                        "Edit in Calendar",
                        key="gen_goto_cal",
                        icon=":material/edit_calendar:",
                        width="stretch",
                    ):
                        _navigate_to("Content Calendar")
                st.dataframe(
                    calendar_to_dataframe(st.session_state.calendar),
                    width="stretch",
                    hide_index=True,
                )

    with tab_single:
        st.caption(
            "Generate a single Week 1 caption set, Week 2 tweet, or Week 2 blog outline and save it directly to Content History."
        )
        with st.form("saas_single_content_form"):
            single_topic = st.text_input(
                "Topic",
                placeholder="e.g., Artificial Intelligence in Education",
            )
            s_col1, s_col2 = st.columns(2)
            with s_col1:
                single_mode = st.selectbox(
                    "Content Format",
                    options=[
                        "Social Media Captions (Week 1 - 3 Variations)",
                        "Twitter/X Post (Week 2 - Few-Shot)",
                        "Blog Outline (Week 2)",
                    ],
                )
            with s_col2:
                single_tone = st.selectbox(
                    "Tone (used for Captions)",
                    options=["casual", "professional", "funny"],
                )
            single_submit = st.form_submit_button(
                "Generate Single Content",
                type="primary",
                width="stretch",
            )

        if single_submit:
            clean_topic = single_topic.strip()
            if not clean_topic:
                st.error("Topic cannot be empty.")
            else:
                banned = _active_banned_words()
                in_guard = check_input_topics([clean_topic], banned_words=banned)
                st.session_state.last_input_guardrail = in_guard
                if not in_guard.passed:
                    st.warning(in_guard.message)
                else:
                    with st.spinner("Generating content with Gemini..."):
                        try:
                            if single_mode.startswith("Social Media Captions"):
                                history_type = "caption"
                                output = generate_caption(topic=clean_topic, tone=single_tone)
                            elif single_mode.startswith("Twitter/X"):
                                history_type = "tweet"
                                output = generate_tweet(topic=clean_topic, use_few_shot=True)
                            else:
                                history_type = "blog_outline"
                                output = generate_blog_outline(topic=clean_topic)
                        except (CaptionGenerationError, ValueError) as exc:
                            st.error(str(exc))
                        else:
                            out_guard = check_generated_output(
                                [
                                    {
                                        "day": "Single",
                                        "type": history_type,
                                        "topic": clean_topic,
                                        "text": output,
                                        "hashtags": [],
                                    }
                                ],
                                banned_words=banned,
                            )
                            if not out_guard.passed:
                                st.error(out_guard.message)
                            else:
                                history = ContentHistory()
                                history.load_history()
                                history.add_entry(history_type, clean_topic, output)
                                history.save_history()
                                st.session_state.history_entries = list(history.entries)
                                st.session_state.last_single_output = output
                                st.success("Generated and saved to Content History (history.json)!")

        if st.session_state.last_single_output:
            st.text_area(
                "Latest Single Content Output",
                value=st.session_state.last_single_output,
                height=220,
            )


# ---------------------------------------------------------------------------
# Page 4: Content History
# ---------------------------------------------------------------------------

def _render_history_page() -> None:
    """Render searchable, filterable Content History powered by history.py."""
    _render_page_header(
        "Archive & Reuse",
        "Content History",
        "Browse, search, and filter previously generated captions, tweets, and blog outlines from history.json.",
    )

    try:
        entries = _load_history_entries()
        st.session_state.history_entries = entries
    except Exception as exc:
        st.error(f"Could not read history.json safely: {exc}")
        return

    if not entries:
        with st.container(border=True):
            st.info(
                "No content history found yet. Generate content in 'Generate Content -> Single Post Studio' or via the CLI."
            )
            if st.button(
                "Go to Generate Content",
                key="hist_go_gen",
                icon=":material/auto_awesome:",
                type="primary",
            ):
                _navigate_to("Generate Content")
        return

    f1, f2, f3 = st.columns([2.2, 1.3, 0.9], vertical_alignment="bottom")
    with f1:
        search_query = st.text_input(
            "Search by topic",
            placeholder="Type a keyword (e.g., Education, Python)...",
        ).strip().lower()
    with f2:
        available_types = sorted({entry.get("type", "unknown") for entry in entries})
        selected_type = st.selectbox(
            "Filter by content type",
            options=["All", *available_types],
        )
    with f3:
        if st.button(
            "Refresh",
            key="hist_refresh_btn",
            icon=":material/refresh:",
            width="stretch",
        ):
            st.session_state.history_entries = _load_history_entries()
            st.rerun()

    filtered = [
        entry
        for entry in reversed(entries)
        if (selected_type == "All" or entry.get("type") == selected_type)
        and (
            not search_query
            or search_query in entry.get("topic", "").lower()
            or search_query in entry.get("output", "").lower()
        )
    ]

    st.caption(f"Showing {len(filtered)} of {len(entries)} stored entry(s).")

    if not filtered:
        st.warning("No history items match your current search or filter.")
        return

    for idx, entry in enumerate(filtered, start=1):
        entry_type = entry.get("type", "post")
        topic = entry.get("topic", "Untitled")
        timestamp = entry.get("timestamp", "Unknown time")
        header = f"{idx}. {topic}  ·  [{entry_type}]  ·  {timestamp}"
        with st.expander(header, expanded=(idx == 1)):
            st.markdown(
                f"{_badge_html(entry_type, 'success')} &nbsp; "
                f"<span style='color:#66736A; font-size:0.84rem;'>Generated on {html.escape(timestamp)}</span>",
                unsafe_allow_html=True,
            )
            st.write("")
            st.write(entry.get("output", ""))


# ---------------------------------------------------------------------------
# Page 5: Guardrails
# ---------------------------------------------------------------------------

def _render_guardrails_page() -> None:
    """Render the dedicated Content Safety Guardrails dashboard."""
    _render_page_header(
        "Safety & Compliance",
        "Guardrails",
        "Inspect input topic checks, output content screening, and active keyword rules.",
    )

    banned = _active_banned_words()
    calendar = st.session_state.calendar
    last_in_guard: GuardrailResult | None = st.session_state.last_input_guardrail

    if calendar:
        out_guard = check_generated_output(calendar, banned_words=banned)
        flagged_count = len(out_guard.matched_words) if not out_guard.passed else 0
    else:
        out_guard = GuardrailResult(
            passed=True,
            matched_words=(),
            message="No saved calendar to scan yet.",
        )
        flagged_count = 0

    g1, g2, g3 = st.columns(3)
    with g1:
        with st.container(border=True):
            st.markdown("**Input Safety**")
            if last_in_guard is None:
                st.markdown(_badge_html("Ready · Monitoring", "success"), unsafe_allow_html=True)
                st.caption("Topics are scanned before any Gemini API request is sent.")
            elif last_in_guard.passed:
                st.markdown(_badge_html("Safe · Last Input Passed", "success"), unsafe_allow_html=True)
                st.caption(last_in_guard.message)
            else:
                st.markdown(_badge_html("Blocked · Input Rejected", "error"), unsafe_allow_html=True)
                st.caption(last_in_guard.message)
    with g2:
        with st.container(border=True):
            st.markdown("**Output Safety**")
            if not calendar:
                st.markdown(_badge_html("Warning · No Calendar", "warning"), unsafe_allow_html=True)
                st.caption("Generate a calendar to scan output text and hashtags.")
            elif out_guard.passed and not st.session_state.calendar_flagged:
                st.markdown(_badge_html("Safe · 0 Flagged", "success"), unsafe_allow_html=True)
                st.caption("All saved calendar items and hashtags passed keyword checks.")
            else:
                st.markdown(
                    _badge_html(f"Blocked · {flagged_count} Term(s) Flagged", "error"),
                    unsafe_allow_html=True,
                )
                st.caption(out_guard.message)
    with g3:
        with st.container(border=True):
            st.markdown("**Configured Rules**")
            st.markdown(_badge_html(f"{len(banned)} Restricted Terms", "success"), unsafe_allow_html=True)
            st.caption("Case-insensitive whole-word matching (`\\b...\\b`) prevents substring false positives.")

    st.warning(GUARDRAIL_LIMITATION_NOTE)

    test_col1, test_col2 = st.columns(2, gap="large")
    with test_col1:
        with st.container(border=True):
            st.subheader("Test Input Guardrail")
            st.caption("Verify whether a topic is allowed or blocked before sending to Gemini.")
            sample_topic = st.text_input(
                "Topic to test",
                placeholder="Try 'Artificial Intelligence' or 'crypto scam'",
                key="guard_test_topic_input",
            )
            if st.button("Check Topic", key="guard_test_topic_btn", type="primary"):
                if not sample_topic.strip():
                    st.warning("Enter a topic to test.")
                else:
                    res = check_input_topics([sample_topic], banned_words=banned)
                    st.session_state.last_input_guardrail = res
                    if res.passed:
                        st.success(res.message)
                    else:
                        st.error(res.message)

    with test_col2:
        with st.container(border=True):
            st.subheader("Test Output Guardrail")
            st.caption("Scan sample caption text and hashtags against active rules.")
            sample_output = st.text_area(
                "Sample output text",
                placeholder="Paste post text or hashtags to test...",
                height=100,
                key="guard_test_output_area",
            )
            if st.button("Scan Output Text", key="guard_test_output_btn", type="primary"):
                if not sample_output.strip():
                    st.warning("Enter text to scan.")
                else:
                    res = check_generated_output(
                        [
                            {
                                "day": "Test",
                                "type": "post",
                                "topic": "Guardrail Check",
                                "text": sample_output,
                                "hashtags": [],
                            }
                        ],
                        banned_words=banned,
                    )
                    if res.passed:
                        st.success(res.message)
                    else:
                        st.error(res.message)

    with st.container(border=True):
        st.subheader("Guardrail Configuration")
        st.caption(
            "Keywords below are enforced across the Streamlit session. Defaults are defined in guardrails.py."
        )
        chips_html = "".join(f'<span class="cf-chip">{html.escape(word)}</span>' for word in banned)
        st.markdown(f'<div style="margin-bottom: 14px;">{chips_html}</div>', unsafe_allow_html=True)

        cfg1, cfg2, cfg3 = st.columns([2, 1.5, 1], vertical_alignment="bottom")
        with cfg1:
            new_word = st.text_input(
                "Add restricted keyword (session)",
                placeholder="e.g., phishing link",
                key="guard_add_word_input",
            ).strip().lower()
        with cfg2:
            if st.button("Add Keyword", key="guard_add_word_btn", width="stretch"):
                if len(new_word) < 3:
                    st.warning("Please enter a keyword with at least 3 characters.")
                elif new_word in [w.lower() for w in banned]:
                    st.info(f"'{new_word}' is already in the restricted list.")
                else:
                    st.session_state.banned_words = [*banned, new_word]
                    st.success(f"Added '{new_word}' to active session guardrails.")
                    st.rerun()
        with cfg3:
            if st.button("Reset Defaults", key="guard_reset_btn", width="stretch"):
                st.session_state.banned_words = list(DEFAULT_BANNED_WORDS)
                st.success("Reset banned words to defaults.")
                st.rerun()


# ---------------------------------------------------------------------------
# Page 6: Evaluation
# ---------------------------------------------------------------------------

def _execute_live_evaluation() -> list[EvalCaseResult]:
    """Run all test cases in eval_prompts.json through evaluate.py with a live progress bar."""
    cases = load_eval_cases(DEFAULT_EVAL_FILE)
    total = len(cases)
    results: list[EvalCaseResult] = []

    progress = st.progress(0, text="Starting evaluation...")
    for index, case in enumerate(cases, start=1):
        case_name = str(case.get("name", case.get("id", f"Test {index}")))
        progress.progress(
            index / total,
            text=f"Running test {index}/{total}: {case_name}...",
        )
        results.append(evaluate_case(case))
    progress.empty()
    return results


def _render_evaluation_results(results: list[EvalCaseResult], heading: str) -> None:
    """Render evaluation metrics, progress bar, table, and styled PASS/FAIL rows."""
    total = len(results)
    passed = sum(1 for r in results if r.passed)
    failed = total - passed
    pass_rate = (passed / total * 100.0) if total else 0.0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Test Cases", total)
    m2.metric("Passed Tests", passed)
    m3.metric("Failed Tests", failed)
    m4.metric("Pass Percentage", f"{pass_rate:.1f}%")

    st.progress(pass_rate / 100.0, text=f"{heading}: {passed}/{total} passed ({pass_rate:.1f}%)")

    summary_rows = [
        {
            "ID": r.test_id,
            "Test Topic / Case": r.name,
            "Execution Mode": r.mode,
            "Status": "PASS" if r.passed else "FAIL",
            "Details / Failure Reason": r.reason,
        }
        for r in results
    ]
    st.dataframe(
        pd.DataFrame(summary_rows),
        width="stretch",
        hide_index=True,
    )

    with st.expander("Detailed Case Breakdown", expanded=False):
        for r in results:
            badge = _badge_html("PASS", "success") if r.passed else _badge_html("FAIL", "error")
            st.markdown(
                f"""
                <div class="cf-card" style="padding: 12px 16px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; gap:10px;">
                        <div>
                            <strong>{html.escape(r.test_id)}</strong> · {html.escape(r.name)}
                            <span style="color:#66736A; font-size:0.82rem;">({html.escape(r.mode)})</span>
                        </div>
                        {badge}
                    </div>
                    <div style="color:#66736A; font-size:0.86rem; margin-top:6px;">
                        {html.escape(r.reason)}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _render_evaluation_page() -> None:
    """Render the Evaluation dashboard wired directly to evaluate.py and eval_prompts.json."""
    _render_page_header(
        "Quality Assurance",
        "Evaluation",
        "Execute the automated eval_prompts.json test suite and inspect real PASS/FAIL results.",
    )

    try:
        eval_cases = load_eval_cases(DEFAULT_EVAL_FILE)
    except Exception as exc:
        st.error(f"Could not load eval_prompts.json: {exc}")
        return

    with st.container(border=True):
        c1, c2, c3 = st.columns([2.4, 1.3, 1.3], vertical_alignment="center")
        with c1:
            st.subheader("Automated Evaluation Suite")
            st.caption(
                f"Loaded {len(eval_cases)} test cases from eval_prompts.json "
                "(8 live Gemini topic checks + 1 local guardrail block test)."
            )
        with c2:
            run_live = st.button(
                "Run Evaluation",
                key="eval_run_live_btn",
                icon=":material/play_arrow:",
                type="primary",
                width="stretch",
            )
        with c3:
            run_local = st.button(
                "Validate Saved Calendar",
                key="eval_run_local_btn",
                icon=":material/task_alt:",
                type="secondary",
                width="stretch",
            )

    if run_live:
        with st.spinner("Running automated evaluation pipeline..."):
            try:
                st.session_state.eval_results = _execute_live_evaluation()
            except Exception as exc:
                st.error(f"Evaluation failed to start: {exc}")

    if run_local:
        st.session_state.saved_eval_results = check_saved_calendar()

    if st.session_state.eval_results is not None:
        st.write("")
        with st.container(border=True):
            st.subheader("Latest Automated Evaluation Report")
            _render_evaluation_results(st.session_state.eval_results, "Automated Suite")
    else:
        with st.container(border=True):
            st.info(
                "Click 'Run Evaluation' to execute the live evaluation suite across all 9 test cases, "
                "or click 'Validate Saved Calendar' to check your existing calendar.json without using API quota."
            )
            preview_cases = pd.DataFrame(
                [
                    {
                        "ID": c.get("id", ""),
                        "Topic": c.get("topic", ""),
                        "Brand Voice": c.get("brand_voice", ""),
                        "Max Length": c.get("max_text_length", 280),
                        "Expect Guardrail Block": bool(c.get("expect_guardrail_block", False)),
                    }
                    for c in eval_cases
                ]
            )
            st.dataframe(preview_cases, width="stretch", hide_index=True)

    if st.session_state.saved_eval_results is not None:
        st.write("")
        with st.container(border=True):
            st.subheader("Saved Calendar Validation (calendar.json)")
            if not st.session_state.saved_eval_results:
                st.warning("No saved calendar.json entries found to validate.")
            else:
                _render_evaluation_results(
                    st.session_state.saved_eval_results,
                    "Saved Calendar Check",
                )


# ---------------------------------------------------------------------------
# Page 7: Settings
# ---------------------------------------------------------------------------

def _render_settings_page() -> None:
    """Render Gemini Configuration (secret-safe) and Application Preferences."""
    _render_page_header(
        "Configuration",
        "Settings",
        "Inspect Google Gemini API configuration status and customize workspace preferences.",
    )

    is_configured, model_name, status_msg = _get_gemini_status()
    env_exists = config.ENV_FILE_PATH.exists()

    col_left, col_right = st.columns(2, gap="large")

    with col_left:
        with st.container(border=True):
            st.subheader("Gemini Configuration")
            st.caption("Reads securely from config.py and .env without exposing secret keys.")

            status_badge = (
                _badge_html("Configured · Connected", "success")
                if is_configured
                else _badge_html("Not Configured", "error")
            )
            env_badge = (
                _badge_html("Found (.env)", "success")
                if env_exists
                else _badge_html("Missing (.env)", "warning")
            )

            st.markdown(
                f"""
                <div class="cf-card" style="background-color:#F7FAF8; margin-top:8px;">
                    <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
                        <span style="color:#66736A;">API Key Status</span>
                        {status_badge}
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
                        <span style="color:#66736A;">Active Provider</span>
                        <strong>{html.escape(config.DEFAULT_PROVIDER.capitalize())}</strong>
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
                        <span style="color:#66736A;">Model Name</span>
                        <code>{html.escape(model_name)}</code>
                    </div>
                    <div style="display:flex; justify-content:space-between;">
                        <span style="color:#66736A;">Environment File</span>
                        {env_badge}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if is_configured:
                st.success("GEMINI_API_KEY is valid and loaded (key value hidden for security).")
            else:
                st.warning(status_msg)

    with col_right:
        with st.container(border=True):
            st.subheader("Application Preferences")
            st.caption("Configure default brand voice and calendar settings for this session.")

            voice_keys = list(prompts.BRAND_VOICES.keys())
            current_voice_idx = (
                voice_keys.index(st.session_state.brand_voice)
                if st.session_state.brand_voice in voice_keys
                else 0
            )
            chosen_voice = st.selectbox(
                "Default Brand Voice",
                options=voice_keys,
                index=current_voice_idx,
                key="settings_brand_voice_select",
            )
            chosen_days = int(
                st.number_input(
                    "Default Calendar Days",
                    min_value=1,
                    max_value=7,
                    value=int(st.session_state.default_num_days),
                    step=1,
                    key="settings_days_input",
                )
            )
            if st.button("Apply Preferences", key="settings_save_prefs", type="primary"):
                st.session_state.brand_voice = chosen_voice
                st.session_state.default_num_days = chosen_days
                st.success("Updated default brand voice and calendar length for this session.")

            st.divider()
            st.markdown("**Application Information**")
            st.caption(
                f"calendar.json: {'Present' if Path(DEFAULT_CALENDAR_FILE).exists() else 'Not created'} "
                f"({len(st.session_state.calendar)} day(s)) · "
                f"history.json: {'Present' if Path(DEFAULT_HISTORY_FILE).exists() else 'Not created'} "
                f"({len(st.session_state.history_entries)} item(s))"
            )
            st.caption("ContentForge · SkillMe Generative AI Internship (Weeks 1–4)")


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

def main() -> None:
    """Render the ContentForge SaaS dashboard and route sidebar pages."""
    st.markdown(_SAAS_CSS, unsafe_allow_html=True)
    _init_session_state()

    active_page = _render_sidebar()
    page_routes = {
        "Overview": _render_overview_page,
        "Content Calendar": _render_calendar_page,
        "Generate Content": _render_generate_page,
        "Content History": _render_history_page,
        "Guardrails": _render_guardrails_page,
        "Evaluation": _render_evaluation_page,
        "Settings": _render_settings_page,
    }
    renderer = page_routes.get(active_page, _render_overview_page)
    renderer()


if __name__ == "__main__":
    main()
