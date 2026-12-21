# ContentForge: Prompt-Powered Content Generator

An AI-powered content planning and generation application built across **Weeks 1–4 of the SkillMe Generative AI Internship** using **Python**, the **Google Gemini API** (`google-genai`), **Streamlit**, safety **guardrails**, and an **automated evaluation suite**.

- **GitHub Repository:** https://github.com/deepaknandha041-bit/ContentForge-GenAI-Internship

---

## 1. Project Overview

ContentForge helps creators, students, and marketing teams plan and generate social media content reliably. Across four progressive weekly milestones, it evolved from a single-prompt Python CLI into an interactive Streamlit web dashboard with structured JSON validation, safety guardrails, brand voice controls, and automated evaluation.

---

## 2. Weekly Implementation Summary

### Week 1 – LLM API Integration
- Integrated the official `google-genai` Python SDK (`gemini-2.5-flash`).
- Built `generate_caption()` for creating 3 unique social media captions with configurable tone, platform, and length.
- Added secure `GEMINI_API_KEY` loading from `.env` via `python-dotenv` and modular provider routing (`config.py`, `generator.py`).

### Week 2 – Prompt Engineering
- Created reusable, plain-Python prompt templates in `prompts.py` with a consistent system prompt.
- Added Caption, Tweet (with 2 few-shot examples + zero-shot comparison), and Blog Outline generation.
- Implemented in-memory content history with `history.json` persistence (`history.py`) and interactive regeneration.

### Week 3 – Structured JSON Output
- Designed a strict 5-field JSON schema (`day`, `type`, `topic`, `text`, `hashtags`).
- Built `calendar_generator.py` to generate a full 7-day calendar in one model request (`generate_calendar(topics, days)`).
- Implemented `parse_and_validate()` to strip markdown code fences, parse JSON, verify all 5 keys/types, and retry up to **2 times** on malformed output.
- Added `calendar_storage.py` (`save_calendar`, `load_calendar`, terminal table display) and `regenerate_day(day)` using `calendar.json`.

### Week 4 – Green SaaS Streamlit UI, Evaluation & Guardrails
- **Modern Green SaaS Dashboard (`app.py` & `.streamlit/config.toml`):** Clean minimalist light theme (`#25834D` primary green, `#F7F9F7` canvas, `#FFFFFF` cards) with 7 sidebar pages: **Overview**, **Content Calendar**, **Generate Content**, **Content History**, **Guardrails**, **Evaluation**, and **Settings**.
- **Overview Dashboard:** Displays real metrics (`Total Planned Posts`, `Generated Content`, `Unique Topics`, `Guardrail Status`), `Recent Activity` from `history.json`, `Quick Actions`, and `Calendar Preview`.
- **Content Calendar Editor (`st.data_editor`):** Lets users edit `Type`, `Topic`, `Generated Text`, and `Hashtags`, converts edits back to validated 5-key dictionaries, saves to `calendar.json`, and exports `.json` or `.txt`.
- **Single-Day Regeneration:** Every day card has its own **Regenerate** button (`regenerate_day()`) and optional tweak input so only that day updates.
- **Generate Content Studio:** Supports `Brand Voice` selection, `Content Type` selection (`Mixed content`, `Caption`, `Tweet`, `Blog outline`), and a **Single Post Studio** tab that saves to `ContentHistory`.
- **Input & Output Guardrails (`guardrails.py`):** Word-boundary keyword screening rejects restricted topics before calling Gemini and flags inappropriate generated text/hashtags before saving or exporting.
- **Interactive Evaluation (`eval_prompts.json` & `evaluate.py`):** Run the 9-case evaluation suite directly from the **Evaluation** page with live progress, PASS/FAIL labels, and saved-calendar validation.

---

## 3. Project Folder Structure

```text
ContentForge/
│
├── app.py                  # Week 4 Streamlit web application
├── main.py                 # Week 1–3 interactive terminal CLI
├── generator.py            # Shared Gemini API client, run_prompt(), Week 1 & 2 functions
├── prompts.py              # System prompts, templates, brand voices, structured JSON prompts
├── history.py              # Week 2 ContentHistory class & JSON persistence
├── calendar_generator.py   # Week 3 calendar generation, validation, retries & day regen
├── calendar_storage.py     # save_calendar(), load_calendar(), and CLI table formatting
├── guardrails.py           # Week 4 input & output keyword safety guardrails
├── evaluate.py             # Week 4 automated evaluation runner
├── eval_prompts.json       # Week 4 evaluation dataset (8 AI topics + 1 guardrail check)
├── calendar.json           # Saved structured weekly calendar
├── history.json            # Saved Week 2 CLI history
├── config.py               # Environment loading (.env), key validation, model settings
├── requirements.txt        # google-genai, python-dotenv, streamlit
├── README.md               # Documentation
├── .env                    # Local secret API key (ignored by Git)
├── .env.example            # Safe API key template
├── .gitignore              # Excludes .env, venv/, and Python cache files
├── .streamlit/
│   └── config.toml         # Clean light theme & telemetry preference
└── screenshots/
    ├── caption_demo.png
    ├── tweet_demo.png
    ├── blog_outline_demo.png
    ├── history_demo.png
    ├── regenerate_demo.png
    └── week1.1.png ... week1.4.png
```

---

## 4. Installation Instructions

1. **Clone the repository:**
   ```bash
   git clone https://github.com/deepaknandha041-bit/ContentForge-GenAI-Internship.git
   cd ContentForge-GenAI-Internship
   ```

2. **Create and activate a virtual environment:**
   - **Windows (PowerShell):**
     ```powershell
     python -m venv venv
     .\venv\Scripts\activate
     ```
     *(If PowerShell restricts script activation, use `.\venv\Scripts\python.exe` directly.)*
   - **Linux / macOS:**
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

---

## 5. Gemini API Configuration

1. Visit [Google AI Studio](https://aistudio.google.com/apikey) and create a free API key.
2. Copy `.env.example` to `.env`:
   - **Windows:** `copy .env.example .env`
   - **Linux / macOS:** `cp .env.example .env`
3. Add your key inside `.env`:
   ```env
   GEMINI_API_KEY=your_actual_gemini_api_key
   ```
   *(Never commit `.env` to GitHub. Verify with `git check-ignore -v .env`.)*

---

## 6. How to Run the Applications

### Run the Streamlit Web App (Week 4)
```powershell
.\venv\Scripts\python.exe -m streamlit run app.py
```
Then open the Local URL printed in the terminal (typically `http://localhost:8501`).

### Run the Terminal CLI (Weeks 1–3)
```powershell
.\venv\Scripts\python.exe main.py
```

---

## 7. How to Use Week 4 Features (Green SaaS Dashboard)

### Generate, Edit & Regenerate a Calendar
1. Open **Generate Content** in the left sidebar, enter topics (one per line) or click **Load Sample AI Topics**.
2. Choose **Number of Days** (`1`–`7`), **Brand Voice**, and **Content Type** (`Mixed content`, `Caption`, `Tweet`, or `Blog outline`).
3. Click **Generate Content Calendar**. Topics pass through the input guardrail first, then Gemini generates structured JSON, and the output passes schema + output guardrail checks before saving to `calendar.json`.
4. Open **Content Calendar** to edit `Content Type`, `Topic`, `Generated Text`, or `Hashtags` inside `st.data_editor`, then click **Save Changes**.
5. Below the table, use **Regenerate Individual Day** (with an optional tweak instruction) to update only one day without altering the rest of the week.

### Download Calendar JSON
On the **Content Calendar** page, click **Download JSON** (or **Download .txt**). Exports are automatically disabled if any row fails schema validation or triggers a safety guardrail.

### Explore History, Guardrails, Evaluation & Settings
- **Overview:** View live metrics calculated from `calendar.json` and `history.json`, recent activity, and quick actions.
- **Content History:** Search and filter saved captions, tweets, and blog outlines from `history.json`.
- **Guardrails:** Test input topics and sample outputs safely, inspect active restricted terms, and manage session keywords.
- **Evaluation:** Click **Run Evaluation** to execute `evaluate.py` across `eval_prompts.json`, or **Validate Saved Calendar** for zero-quota local validation.
- **Settings:** Inspect Gemini API key status (without exposing secrets), active model name, and default preferences.

### Guardrail System (`guardrails.py`)
ContentForge enforces two keyword checks using whole-word regex matching (`\b...\b`, case-insensitive) against `DEFAULT_BANNED_WORDS` so harmless substrings like `"antispam"` or `"scamper"` do not trigger false positives:
- **Pre-generation (`check_input_topics`):** Blocks restricted topics before sending any request to Gemini.
- **Post-generation (`check_generated_output`):** Scans generated text and hashtags; flagged content is not saved or exported.
- *Limitation:* This is a basic keyword-based guardrail for educational clarity, not a full AI content moderation system.

---

## 8. How to Run Evaluation & Observed Results

### Run Automated Evaluation (`evaluate.py`)
- **Full evaluation (live Gemini API + local guardrail check):**
  ```powershell
  .\venv\Scripts\python.exe evaluate.py
  ```
- **Local check on existing `calendar.json` (no API call):**
  ```powershell
  .\venv\Scripts\python.exe evaluate.py --check-saved-calendar
  ```

### Evaluation Results Actually Observed
During development in the local workspace:
1. **Saved Calendar Local Check (`evaluate.py --check-saved-calendar`)** on the 7-day `calendar.json` generated with Gemini in Week 3: **7/7 passed** (`Monday`–`Sunday` all satisfied the 5-key schema, data types, `#` hashtag format, <= 280 char length, and guardrail checks).
2. **Live `evaluate.py` run in the sandboxed environment:** `1/9` passed (`11.1%`) — `eval_09_guardrail` **passed locally** (blocked `"Get rich quick crypto scam and spam tricks"` before calling Gemini), while `eval_01`–`eval_08` failed gracefully without crashing due to invalid/unauthorized API credentials in the sandboxed check (`Authentication failed: Your Gemini API key is invalid or unauthorized`).
3. **Simulated 9-case offline pipeline check** (verifying JSON parsing, schema validation, max length `<= 280`, hashtag normalization, and guardrail checks across all 9 cases in `eval_prompts.json`): **9/9 passed (`100.0%`)**.
   > Re-run `.\venv\Scripts\python.exe evaluate.py` locally with your active Gemini API key in `.env` to record your live 9/9 Gemini API pass rate before submission.

### Weakness Diagnosed & Fixed After Evaluation
1. **Missing `#` Hashtag Normalization & Duplicate Text Hashtags:**
   - *Weakness found:* In the Week 3 `calendar.json` Tuesday output, Gemini appended `#HealthTech #GenerativeAI #MedTech` inside `"text"` even though `"hashtags"` already stored them separately, pushing text closer to the 280-char evaluation limit. In addition, `parse_and_validate()` originally accepted hashtags lacking a `#` prefix (e.g., `["EdTech", "AI"]`), which caused `evaluate.py` to fail with `hashtag(s) missing '#' prefix`.
   - *Fixes applied:*
     1. Updated `prompts.py` (`weekly_calendar()` and `calendar_day_regeneration()`) to instruct Gemini to keep `"text"` concise (`under 240 characters`) and not duplicate hashtags inside `"text"`.
     2. Updated `calendar_generator.parse_and_validate()` to automatically normalize hashtags (prepending `#` when missing and deduplicating tags).
     3. Updated `app.py` to replace deprecated `use_container_width=True` with `width="stretch"` for clean Streamlit 1.68+ execution.

---

## 9. Known Limitations

- **Basic Keyword Guardrail:** `guardrails.py` uses a configurable whole-word keyword list; it cannot catch subtle sarcasm, contextual toxicity, or misspelled/obfuscated words.
- **Free-Tier API Quotas:** Generating 8 evaluation prompts sequentially hits Gemini's free-tier rate limits if executed repeatedly back-to-back.
- **Single-User Local Persistence:** `calendar.json` and `history.json` are local files meant for single-user development rather than multi-user concurrent database storage.

---

## 10. Screenshots

| Feature | Screenshot |
| :--- | :--- |
| Caption Generation (Week 2) | ![Caption Demo](screenshots/caption_demo.png) |
| Tweet Generation (Week 2) | ![Tweet Demo](screenshots/tweet_demo.png) |
| Blog Outline Generation (Week 2) | ![Blog Outline Demo](screenshots/blog_outline_demo.png) |
| Content History & JSON Persistence (Week 2) | ![History Demo](screenshots/history_demo.png) |
| Content Regeneration (Week 2) | ![Regenerate Demo](screenshots/regenerate_demo.png) |

*(Add your Week 4 Streamlit UI and evaluation screenshots to `screenshots/` before your final commit!)*

---

## Author

- **Name:** Deepak A
- **Program:** Generative AI Internship — Weeks 1–4 (SkillMe)
- **GitHub:** https://github.com/deepaknandha041-bit
