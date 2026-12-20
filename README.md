# ContentForge: Prompt-Powered Content Generator

An interactive Python CLI application built during the **SkillMe Generative AI Internship (Weeks 1, 2 & 3)** that uses the **Google Gemini API** (`google-genai` SDK), reusable prompt templates, and structured JSON generation to create captions, tweets, blog outlines, and automated 7-day content calendars.

- **GitHub Repository:** https://github.com/deepaknandha041-bit/ContentForge-GenAI-Internship

---

## Project Introduction

ContentForge grew across three internship milestones:
- **Week 1:** Built a secure, modular Gemini CLI for generating unique social media captions.
- **Week 2:** Added reusable prompt templates (`prompts.py`), few-shot prompting, zero-shot vs. few-shot comparison, content history with `history.json`, and interactive regeneration.
- **Week 3:** Upgraded ContentForge with **structured JSON output**, strict schema validation (`parse_and_validate`), an automatic retry loop (up to 2 retries), one-shot **7-day content calendar generation**, `calendar.json` persistence, a formatted terminal calendar table, and single-day calendar regeneration.

---

## Features

### Week 1 Features
- Secure `GEMINI_API_KEY` loading from `.env` using `python-dotenv`.
- Integration with Google's official `google-genai` SDK (`gemini-2.5-flash`).
- Backward-compatible `generate_caption()` generating 3 unique captions with tone, platform, length, and hashtag options.
- Modular provider registry (`_PROVIDER_HANDLERS`) ready for future LLM providers such as Groq.
- Graceful error handling for invalid API keys, quota limits, server issues, network errors, and empty inputs.

### Week 2 Features
- **3 Core Content Types:** Generate **Social Media Captions**, **Twitter/X Posts**, and **Blog Outlines**.
- **Consistent System Prompt & Reusable Templates (`prompts.py`):** Plain-Python prompt functions with Professional, Friendly, Funny, and Motivational tones.
- **Few-Shot Tweet Prompting & Comparison:** Includes 2 concrete topic/tweet examples and side-by-side Zero-Shot vs. Few-Shot comparison.
- **Content History & JSON Persistence (`history.py` & `history.json`):** Stores `type`, `topic`, `output`, and `timestamp` across restarts.
- **Regenerate Last Content:** Revises the latest entry using custom instructions (e.g., *"Make it shorter"*) and saves the update as a new history item.

### Week 3 Features
- **Structured 5-Field JSON Schema:** Every calendar entry follows `day`, `type`, `topic`, `text`, and `hashtags`.
- **Single-Request Weekly Calendar (`generate_calendar`):** Generates a full 7-day content calendar in one Gemini API call using structured JSON instructions and an exact JSON example.
- **JSON Parsing & Schema Validation (`parse_and_validate`):** Strips accidental markdown code fences (```` ```json ... ``` ````), parses with `json.loads()`, checks array structure, validates non-empty strings for `day`/`type`/`topic`/`text`, and checks `hashtags` is a list of strings.
- **Automatic Retry Mechanism (Max 2 Retries):** Captures validation errors, sends the invalid model output + error back to Gemini to request corrected JSON, and stops cleanly after 2 retries if still invalid.
- **Calendar Persistence (`calendar_storage.py` & `calendar.json`):** `save_calendar()` and `load_calendar()` store and reload the weekly calendar in UTF-8 JSON across restarts.
- **Formatted Terminal Table (`View Calendar`):** Displays Day, Type, Topic, Generated Text, and Hashtags in an aligned terminal table and handles missing calendars gracefully.
- **Regenerate One Day (`regenerate_day`):** Updates only the chosen day (with optional modification instructions) while keeping all other days unchanged.

---

## Technologies Used

- **Python 3.10+**
- **Google Gemini API** (`gemini-2.5-flash`)
- **Official Google GenAI Python SDK** (`google-genai`)
- **python-dotenv**
- **Python Built-in Modules:** `json`, `re`, `datetime`, `pathlib`, `shutil`, `textwrap`, `os`
- **Git & GitHub**
- **VS Code**

---

## Project Structure

```text
ContentForge-GenAI-Internship/
│
├── main.py                # Interactive 10-option CLI menu (Weeks 1, 2 & 3)
├── generator.py           # Gemini API engine, shared run_prompt(), Week 1 & 2 generators
├── prompts.py             # System prompts, Week 2 templates, and Week 3 JSON prompts
├── history.py             # ContentHistory class for in-memory list + history.json persistence
├── history.json           # Saved Week 2 content history across restarts
├── calendar_generator.py  # Weekly calendar generation, JSON validation, retries & day regen
├── calendar_storage.py    # save_calendar(), load_calendar(), and terminal table formatting
├── calendar.json          # Saved 7-day structured content calendar (created after generation)
├── config.py              # Environment loading (.env), key validation, model config
├── requirements.txt       # Python dependencies (google-genai, python-dotenv)
├── README.md              # Project documentation
├── .env                   # Local secret API key (ignored by Git)
├── .env.example           # Safe environment variable template
├── .gitignore             # Excludes .env, venv/, and Python cache files
│
└── screenshots/
    ├── caption_demo.png
    ├── tweet_demo.png
    ├── blog_outline_demo.png
    ├── history_demo.png
    └── regenerate_demo.png
```

---

## Installation Instructions

1. **Clone the repository:**

   ```bash
   git clone https://github.com/deepaknandha041-bit/ContentForge-GenAI-Internship.git
   cd ContentForge-GenAI-Internship
   ```

2. **Create a virtual environment:**

   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment:**

   - **Windows (PowerShell / Command Prompt):**
     ```cmd
     venv\Scripts\activate
     ```
     *(If PowerShell blocks script activation, run `.\venv\Scripts\python.exe` directly instead of `python`.)*

   - **Linux / macOS:**
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

---

## Gemini API Configuration

1. Open [Google AI Studio](https://aistudio.google.com/apikey) and sign in with your Google account.
2. Click **Create API key** and copy your free-tier Gemini API key.
3. Copy `.env.example` to `.env`:
   - **Windows:** `copy .env.example .env`
   - **Linux / macOS:** `cp .env.example .env`
4. Open `.env` and set your API key:

   ```env
   GEMINI_API_KEY=your_actual_gemini_api_key
   ```

   *(Optionally set `GEMINI_MODEL=gemini-2.5-flash` if you want to override the default model.)*

---

## How to Run the Project

With your virtual environment active (or using `.\venv\Scripts\python.exe` on Windows), run:

```bash
python main.py
```

### CLI Menu Options

```text
========================================
CONTENTFORGE – AI CONTENT GENERATOR
========================================
1. Generate Caption
2. Generate Tweet
3. Generate Blog Outline
4. View History
5. Regenerate Last Content
6. Compare Few-Shot Tweet Prompting
7. Generate Weekly Content Calendar
8. View Calendar
9. Regenerate One Calendar Day
10. Quit
```

---

## How to Generate and View a Weekly Calendar (Week 3)

1. Start the application (`.\venv\Scripts\python.exe main.py`).
2. Choose **`7`** (`Generate Weekly Content Calendar`).
3. Pick how to enter your topics:
   - **`1`**: Enter 7 topics one day at a time (`Monday` through `Sunday`).
   - **`2`**: Enter comma-separated topics.
   - **`3`**: Use the 7 built-in AI sample topics (`Artificial Intelligence in Education`, `Generative AI in Healthcare`, `Machine Learning for Beginners`, `AI Agents`, `Responsible AI`, `Future of Robotics`, `Data Science Careers`).
4. ContentForge sends one structured JSON request to Gemini, validates all 7 items with `parse_and_validate()` (automatically retrying up to 2 times if the JSON needs repair), saves the result to `calendar.json`, and displays the formatted table.
5. Choose **`8`** (`View Calendar`) anytime—even after restarting the app—to load `calendar.json` and view the formatted table.
6. Choose **`9`** (`Regenerate One Calendar Day`) to update a single day (for example `Wednesday`) with an optional instruction while leaving the other 6 days untouched.

---

## Example JSON Output (`calendar.json`)

Every item stored in `calendar.json` matches this exact 5-field schema:

```json
[
  {
    "day": "Monday",
    "type": "caption",
    "topic": "Artificial Intelligence in Education",
    "text": "AI is helping teachers personalize lessons so every student can learn at their own pace.",
    "hashtags": ["#AIinEducation", "#EdTech", "#FutureOfLearning"]
  },
  {
    "day": "Tuesday",
    "type": "tweet",
    "topic": "Generative AI in Healthcare",
    "text": "From faster medical summaries to smarter diagnostics, Generative AI is giving clinicians more time with patients.",
    "hashtags": ["#HealthTech", "#GenerativeAI"]
  }
]
```

---

## Screenshots

| Feature | Screenshot |
| :--- | :--- |
| Caption Generation | ![Caption Demo](screenshots/caption_demo.png) |
| Tweet Generation | ![Tweet Demo](screenshots/tweet_demo.png) |
| Blog Outline Generation | ![Blog Outline Demo](screenshots/blog_outline_demo.png) |
| Content History & JSON Persistence | ![History Demo](screenshots/history_demo.png) |
| Content Regeneration | ![Regenerate Demo](screenshots/regenerate_demo.png) |

---

## Security Considerations

- Never commit `.env` or hardcode API keys in source files.
- `.gitignore` excludes `.env`, `venv/`, and `__pycache__/`.
- Verify before committing:
  ```bash
  git status
  git check-ignore .env
  git ls-files
  ```

---

## Author

- **Name:** Deepak A
- **Program:** Generative AI Internship — Weeks 1, 2 & 3 (SkillMe)
- **GitHub:** https://github.com/deepaknandha041-bit
