"""Streamlit web application for ContentForge – AI Content Calendar Planner (Week 4)."""

from __future__ import annotations

import json
import re
from typing import Any

import pandas as pd
import streamlit as st

import prompts
from calendar_generator import (
    CalendarGenerationError,
    CalendarValidationError,
    generate_calendar,
    regenerate_day,
)
from calendar_storage import (
    is_valid_calendar_item,
    load_calendar,
    save_calendar,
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
    check_generated_output,
    check_input_topics,
)

st.set_page_config(
    page_title="ContentForge – AI Content Calendar Planner",
    page_icon="📅",
    layout="wide",
    initial_sidebar_state="expanded",
)

_LIGHT_UI_CSS = """
<style>
    .stApp {
        background-color: #FFFFFF;
        color: #0F172A;
    }
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1120px;
    }
    div[data-testid="stMetric"] {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 12px 16px;
    }
    .day-card {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 12px 16px;
        margin-bottom: 8px;
    }
</style>
"""


def parse_topics_input(raw_text: str) -> list[str]:
    """Parse topics entered either one per line or comma-separated."""
    if not isinstance(raw_text, str) or not raw_text.strip():
        return []
    parts = re.split(r"[\n,]+", raw_text)
    return [part.strip() for part in parts if part.strip()]


def parse_hashtags_cell(raw_value: Any) -> list[str]:
    """Convert an edited hashtags string or list into normalized hashtag strings."""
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
    """Convert a list of calendar dictionaries into a DataFrame for st.data_editor."""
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
    """Convert an edited Streamlit DataFrame back into the 5-key calendar JSON list."""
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
    """Format the validated calendar into a clean plain-text export."""
    lines = ["ContentForge – Weekly Content Calendar", "=" * 42, ""]
    for item in calendar:
        hashtags_str = " ".join(item.get("hashtags", []))
        lines.extend(
            [
                f"{item['day']} ({item['type'].upper()}) – {item['topic']}",
                item["text"],
                f"Hashtags: {hashtags_str}" if hashtags_str else "Hashtags: None",
                "-" * 42,
            ]
        )
    return "\n".join(lines)


def _init_session_state() -> None:
    """Initialize Streamlit session state variables cleanly on first run."""
    if "calendar" not in st.session_state:
        st.session_state.calendar = load_calendar()
    if "calendar_flagged" not in st.session_state:
        st.session_state.calendar_flagged = False
    if "flagged_reason" not in st.session_state:
        st.session_state.flagged_reason = ""
    if "last_generation_params" not in st.session_state:
        st.session_state.last_generation_params = None
    if "topics_text" not in st.session_state:
        st.session_state.topics_text = "\n".join(prompts.SAMPLE_WEEKLY_TOPICS)
    if "brand_voice" not in st.session_state:
        st.session_state.brand_voice = prompts.DEFAULT_BRAND_VOICE
    if "editor_version" not in st.session_state:
        st.session_state.editor_version = 0


def _run_calendar_generation(
    topics: list[str],
    num_days: int,
    brand_voice: str,
) -> None:
    """Validate topics via guardrails, generate via Gemini, check output, and save."""
    if not topics:
        st.error("Please enter at least one topic before generating a calendar.")
        return

    input_guard = check_input_topics(topics)
    if not input_guard.passed:
        st.warning(input_guard.message)
        return

    selected_days = list(prompts.DEFAULT_CALENDAR_DAYS[:num_days])
    st.session_state.last_generation_params = {
        "topics": topics,
        "num_days": num_days,
        "brand_voice": brand_voice,
    }

    with st.spinner("Generating structured JSON content calendar with Gemini..."):
        try:
            generated = generate_calendar(
                topics=topics,
                days=selected_days,
                brand_voice=brand_voice,
            )
        except (
            CalendarGenerationError,
            CalendarValidationError,
            CaptionGenerationError,
            ValueError,
        ) as exc:
            st.error(f"Could not generate calendar: {exc}")
            return

    output_guard = check_generated_output(generated)
    if not output_guard.passed:
        st.session_state.calendar_flagged = True
        st.session_state.flagged_reason = output_guard.message
        st.error(output_guard.message)
        return

    st.session_state.calendar_flagged = False
    st.session_state.flagged_reason = ""
    if save_calendar(generated):
        st.session_state.calendar = generated
        st.session_state.editor_version += 1
        st.success(
            f"Generated and saved a {len(generated)}-day calendar using '{brand_voice}' voice."
        )
    else:
        st.session_state.calendar = generated
        st.session_state.editor_version += 1
        st.warning("Generated calendar in memory, but could not write calendar.json.")


def _render_sidebar() -> str:
    """Render sidebar navigation, brand voice selection, and guardrail summary."""
    st.sidebar.header("Navigation")
    section = st.sidebar.selectbox(
        "Choose Workspace",
        options=[
            "Content Calendar Planner",
            "Classic Content Tools (Week 1 & 2)",
            "Guardrails & Evaluation Info",
        ],
    )

    st.sidebar.divider()
    st.sidebar.subheader("Brand Voice")
    selected_voice = st.sidebar.selectbox(
        "Select Brand Voice",
        options=list(prompts.BRAND_VOICES.keys()),
        index=list(prompts.BRAND_VOICES.keys()).index(st.session_state.brand_voice),
    )
    st.session_state.brand_voice = selected_voice
    st.sidebar.caption(prompts.BRAND_VOICES[selected_voice])

    st.sidebar.divider()
    st.sidebar.subheader("Safety Guardrails")
    st.sidebar.caption(
        f"Active input & output keyword checks ({len(DEFAULT_BANNED_WORDS)} restricted terms)."
    )
    st.sidebar.caption(GUARDRAIL_LIMITATION_NOTE)
    return section


def _render_planner_section() -> None:
    """Render the Week 4 AI Content Calendar Planner workspace."""
    col_header_1, col_header_2 = st.columns([3, 1])
    with col_header_1:
        st.subheader("1. Generate Weekly Content Calendar")
        st.write(
            "Enter one or more topics, choose how many days to plan, and select a brand voice."
        )
    with col_header_2:
        if st.button("Load Sample AI Topics", width="stretch"):
            st.session_state.topics_text = "\n".join(prompts.SAMPLE_WEEKLY_TOPICS)
            st.rerun()

    with st.form("calendar_generator_form"):
        raw_topics = st.text_area(
            "Topics (one per line or comma-separated)",
            value=st.session_state.topics_text,
            height=150,
            help="Provide up to 7 topics. If fewer than the selected days are given, topics cycle cleanly.",
        )
        col_days, col_voice = st.columns(2)
        with col_days:
            num_days = int(
                st.number_input(
                    "Number of days",
                    min_value=1,
                    max_value=7,
                    value=7,
                    step=1,
                )
            )
        with col_voice:
            form_voice = st.selectbox(
                "Brand voice for this calendar",
                options=list(prompts.BRAND_VOICES.keys()),
                index=list(prompts.BRAND_VOICES.keys()).index(st.session_state.brand_voice),
            )

        submitted = st.form_submit_button(
            "Generate Content Calendar",
            type="primary",
            width="stretch",
        )

    if submitted:
        st.session_state.topics_text = raw_topics
        st.session_state.brand_voice = form_voice
        parsed_topics = parse_topics_input(raw_topics)
        _run_calendar_generation(parsed_topics, num_days, form_voice)

    if st.session_state.calendar_flagged:
        st.error(st.session_state.flagged_reason)
        if st.session_state.last_generation_params and st.button(
            "Regenerate Safely",
            type="secondary",
        ):
            params = st.session_state.last_generation_params
            _run_calendar_generation(
                params["topics"],
                params["num_days"],
                params["brand_voice"],
            )

    st.divider()
    st.subheader("2. Editable Content Calendar")

    calendar: list[dict[str, Any]] = st.session_state.calendar
    if not calendar:
        st.info("No saved calendar yet. Generate a content calendar above to get started.")
        return

    m1, m2, m3 = st.columns(3)
    m1.metric("Planned Days", len(calendar))
    m2.metric("Unique Topics", len({item["topic"] for item in calendar}))
    m3.metric("Active Brand Voice", st.session_state.brand_voice)

    df = calendar_to_dataframe(calendar)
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
                options=["caption", "tweet", "post", "blog_teaser"],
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

    col_save, col_reload = st.columns([1, 1])
    with col_save:
        if st.button("Save Calendar Changes", type="primary", width="stretch"):
            try:
                updated_calendar = dataframe_to_calendar(edited_df)
            except ValueError as exc:
                st.error(str(exc))
            else:
                guard = check_generated_output(updated_calendar)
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
                        st.success("Edited calendar saved to calendar.json!")
                        st.rerun()

    with col_reload:
        if st.button("Reload Saved calendar.json", width="stretch"):
            st.session_state.calendar = load_calendar()
            st.session_state.calendar_flagged = False
            st.session_state.flagged_reason = ""
            st.session_state.editor_version += 1
            st.success("Reloaded calendar from calendar.json.")
            st.rerun()

    st.divider()
    st.subheader("3. Regenerate Individual Days")
    st.caption("Click Regenerate on any single day without overwriting the rest of your week.")

    for idx, item in enumerate(st.session_state.calendar):
        day_name = item["day"]
        with st.container(border=True):
            c1, c2, c3 = st.columns([4, 2, 1.5])
            with c1:
                st.markdown(f"**{day_name}** · `{item['type']}` · {item['topic']}")
                st.write(item["text"])
                if item.get("hashtags"):
                    st.caption(" ".join(item["hashtags"]))
            with c2:
                tweak = st.text_input(
                    f"Optional instruction for {day_name}",
                    placeholder="e.g., Make it shorter",
                    key=f"tweak_{day_name}_{idx}",
                    label_visibility="collapsed",
                )
            with c3:
                if st.button(
                    f"Regenerate {day_name}",
                    key=f"regen_btn_{day_name}_{idx}",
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
                            day_guard = check_generated_output([updated_item])
                            if not day_guard.passed:
                                st.error(
                                    f"Regenerated content for {day_name} was blocked by output guardrail: "
                                    f"{day_guard.message}"
                                )
                            else:
                                save_calendar(updated)
                                st.session_state.calendar = updated
                                st.session_state.calendar_flagged = False
                                st.session_state.editor_version += 1
                                st.success(f"Updated {day_name}!")
                                st.rerun()

    st.divider()
    st.subheader("4. Download Validated Calendar")

    export_guard = check_generated_output(st.session_state.calendar)
    all_valid = all(is_valid_calendar_item(item) for item in st.session_state.calendar)
    if st.session_state.calendar_flagged or not all_valid or not export_guard.passed:
        st.warning(
            "Downloads are disabled until the calendar passes schema validation and safety guardrails."
        )
        return

    json_payload = json.dumps(st.session_state.calendar, indent=2, ensure_ascii=False)
    txt_payload = format_calendar_as_text(st.session_state.calendar)

    dl_col1, dl_col2 = st.columns(2)
    with dl_col1:
        st.download_button(
            label="Download calendar.json",
            data=json_payload,
            file_name="calendar.json",
            mime="application/json",
            width="stretch",
        )
    with dl_col2:
        st.download_button(
            label="Download Readable .txt Calendar",
            data=txt_payload,
            file_name="content_calendar.txt",
            mime="text/plain",
            width="stretch",
        )


def _render_classic_tools_section() -> None:
    """Expose Week 1 & Week 2 single-content generators safely inside Streamlit."""
    st.subheader("Classic Content Tools (Weeks 1 & 2)")
    st.write(
        "Generate individual captions, few-shot tweets, or blog outlines using your existing Week 1 & 2 pipelines."
    )

    tool_choice = st.selectbox(
        "Select content generator",
        options=[
            "3 Social Media Captions (Week 1)",
            "Twitter/X Post (Week 2 Few-Shot)",
            "Blog Outline (Week 2)",
        ],
    )
    topic = st.text_input("Topic", placeholder="e.g., Artificial Intelligence in Education")

    tone = "casual"
    if tool_choice == "3 Social Media Captions (Week 1)":
        tone = st.selectbox("Tone", options=["casual", "professional", "funny"])

    if st.button("Generate Content", type="primary"):
        if not topic.strip():
            st.error("Topic cannot be empty.")
            return

        guard = check_input_topics([topic])
        if not guard.passed:
            st.warning(guard.message)
            return

        with st.spinner("Generating content with Gemini..."):
            try:
                if tool_choice == "3 Social Media Captions (Week 1)":
                    result = generate_caption(topic=topic, tone=tone)
                elif tool_choice == "Twitter/X Post (Week 2 Few-Shot)":
                    result = generate_tweet(topic=topic, use_few_shot=True)
                else:
                    result = generate_blog_outline(topic=topic)
            except (CaptionGenerationError, ValueError) as exc:
                st.error(str(exc))
                return

        out_guard = check_generated_output(
            [{"day": "Single", "type": "post", "topic": topic, "text": result, "hashtags": []}]
        )
        if not out_guard.passed:
            st.error(out_guard.message)
            return

        st.success("Content generated!")
        st.text_area("Generated Output", value=result, height=220)


def _render_guardrails_eval_section() -> None:
    """Display guardrail rules, brand voice guide, and evaluation instructions."""
    st.subheader("Content Safety Guardrails")
    st.info(GUARDRAIL_LIMITATION_NOTE)
    st.write("**Configured restricted keywords (matched case-insensitively on whole words):**")
    st.code(", ".join(DEFAULT_BANNED_WORDS), language="text")

    st.subheader("Brand Voice Options")
    for voice_name, voice_desc in prompts.BRAND_VOICES.items():
        st.markdown(f"- **{voice_name}:** {voice_desc}")

    st.subheader("Automated Evaluation (`evaluate.py`)")
    st.write(
        "Run the automated evaluation suite in your VS Code terminal to verify schema keys, "
        "data types, text length limits, and guardrail behavior across 9 test cases:"
    )
    st.code(
        ".\\venv\\Scripts\\python.exe evaluate.py\n"
        ".\\venv\\Scripts\\python.exe evaluate.py --check-saved-calendar",
        language="powershell",
    )


def main() -> None:
    """Entry point for the ContentForge Streamlit web interface."""
    st.markdown(_LIGHT_UI_CSS, unsafe_allow_html=True)
    _init_session_state()

    st.title("ContentForge – AI Content Calendar Planner")
    st.caption(
        "Week 4 Streamlit Dashboard · Powered by Google Gemini, Structured JSON Validation, "
        "Content Safety Guardrails, and Brand Voice Controls"
    )

    section = _render_sidebar()
    if section == "Content Calendar Planner":
        _render_planner_section()
    elif section == "Classic Content Tools (Week 1 & 2)":
        _render_classic_tools_section()
    else:
        _render_guardrails_eval_section()


if __name__ == "__main__":
    main()
