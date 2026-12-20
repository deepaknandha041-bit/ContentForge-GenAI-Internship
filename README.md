# ContentForge: Prompt-Powered Content Generator

An interactive Python CLI application built during the **SkillMe Generative AI Internship (Weeks 1 & 2)** that uses the **Google Gemini API** (`google-genai` SDK) and reusable prompt templates to generate social media captions, Twitter/X posts, and structured blog outlines.

- **GitHub Repository:** https://github.com/deepaknandha041-bit/ContentForge-GenAI-Internship

---

## Project Introduction

ContentForge started in Week 1 as a modular Gemini-powered social media caption generator. In **Week 2**, it expanded into a multi-format content assistant with:
- A consistent system prompt and plain-Python reusable prompt templates (`prompts.py`).
- Few-shot prompting for consistent Twitter/X formatting, plus a zero-shot vs. few-shot comparison tool.
- In-memory content history (`history.py`) with persistent `history.json` storage across restarts.
- Interactive content regeneration using follow-up modification instructions.

---

## Features

### Week 1 Features
- Secure `GEMINI_API_KEY` loading from `.env` using `python-dotenv`.
- Integration with Google's official `google-genai` SDK (`gemini-2.5-flash`).
- Backward-compatible `generate_caption()` function generating 3 unique captions with tone, platform, length, and hashtag options.
- Modular provider registry (`_PROVIDER_HANDLERS`) ready for future LLM providers such as Groq.
- Graceful error handling for invalid API keys, quota limits, server issues, network errors, and empty inputs.

### Week 2 Features
- **3 Content Types**: Generate **Social Media Captions**, **Twitter/X Posts**, and **Blog Outlines**.
- **Consistent System Prompt**: Guides tone, formatting, and relevance across all generation modes.
- **Parameterized Caption Tones**: Supports **Professional**, **Friendly**, **Funny**, and **Motivational** tones (plus Week 1's **Casual**).
- **Few-Shot Tweet Prompting & Comparison**: Includes 2 concrete topic/tweet examples and lets you compare zero-shot vs. few-shot tweets side by side.
- **Content History (`ContentHistory`)**: Tracks `type`, `topic`, `output`, and `timestamp` for every generated item.
- **JSON Persistence (`history.json`)**: Loads saved entries at startup and saves updates on exit.
- **Regenerate Last Content**: Revises the latest output using custom instructions (such as *"Make it shorter"* or *"Use simpler English"*) and saves the revision as a new history entry.

---

## Technologies Used

- **Python 3.10+**
- **Google Gemini API** (`gemini-2.5-flash`)
- **Official Google GenAI Python SDK** (`google-genai`)
- **python-dotenv**
- **Python Built-in Modules**: `json`, `datetime`, `pathlib`, `os`
- **Git & GitHub**
- **VS Code**

---

## Project Structure

```text
ContentForge-GenAI-Internship/
│
├── main.py                # Week 2 interactive 7-option CLI menu & persistence loop
├── generator.py           # Gemini API engine, Week 1 + Week 2 generators, error handling
├── prompts.py             # System prompt and reusable prompt template functions
├── history.py             # ContentHistory class for in-memory list + JSON persistence
├── history.json           # Saved content history across application restarts
├── config.py              # Environment variable loading (.env), validation, model config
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

## How to Execute the Application

With your virtual environment active (or using `.\venv\Scripts\python.exe` on Windows), run:

```bash
python main.py
```

---

## CLI Menu Explanation

When `main.py` starts, it loads existing history from `history.json` and displays:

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
7. Quit
```

- **1. Generate Caption**: Prompts for a topic and tone (`Professional`, `Friendly`, `Funny`, or `Motivational`) and saves the caption to history.
- **2. Generate Tweet**: Generates a Twitter/X post using the few-shot prompt template and saves it to history.
- **3. Generate Blog Outline**: Generates a blog title with 4–6 numbered headings and one-line descriptions.
- **4. View History**: Prints all stored entries from memory/JSON with timestamps, types, and topics.
- **5. Regenerate Last Content**: Shows the latest entry, accepts a modification instruction (e.g., *"Make it shorter"*), generates a revised version, and stores it as a new history entry.
- **6. Compare Few-Shot Tweet Prompting**: Generates one tweet without examples (zero-shot) and one with few-shot examples side by side.
- **7. Quit**: Saves all history entries to `history.json` and exits cleanly.

---

## How Week 2 Features Work

### Prompt Templates (`prompts.py`)
All prompt templates are implemented as plain Python functions returning formatted strings without external templating frameworks:
- `SYSTEM_PROMPT`: Keeps the assistant focused, concise, and platform-appropriate.
- `caption(topic, tone)`: Inserts tone guidelines (`professional`, `friendly`, `funny`, `motivational`, `casual`) and formatting rules.
- `tweet(topic, use_few_shot=True)`: Builds a Twitter/X prompt under 280 characters with optional few-shot examples.
- `blog_outline(topic)`: Enforces a `Title:` followed by 4–6 numbered `Heading - One-line description` lines.
- `regenerate(content_type, topic, previous_output, instruction)`: Combines prior output with the user's revision instruction.

### Few-Shot Prompting
Inside `prompts.tweet()`, two `(Example topic, Example tweet)` pairs teach the model the expected punchy two-sentence rhythm, character limit, and hashtag placement. Using Menu Option **6**, ContentForge runs both `use_few_shot=False` and `use_few_shot=True` on the same topic so differences in format and consistency are immediately visible.

### Content History & JSON Persistence (`history.py` & `history.json`)
`ContentHistory` stores entries in `self.entries` (a Python `list` of dictionaries with `type`, `topic`, `output`, and `timestamp` via `datetime.now()`).
- On startup, `load_history()` reads `history.json` and safely recovers with an empty list if the file is missing or contains invalid JSON.
- On exit (including `Ctrl+C`), `save_history()` writes all entries in UTF-8 JSON format so previous runs remain available after restarting.

### Regeneration
`generator.regenerate_content()` sends the most recent history entry's type, topic, output, and the user's modification instruction (such as *"Make it shorter"*) back to Gemini, displaying the updated result and preserving both versions in history.

---

## Sample Outputs (Topic: `Artificial Intelligence in Education`)

### 1. Caption (Motivational)
> Artificial Intelligence isn't here to replace the classroom; it's here to unlock every student's limitless potential by making learning truly personal. Let's embrace these incredible tools to spark curiosity, build confidence, and shape a brighter future for education. The future of learning is bright—let's step into it together!
>
> `#EdTech #AIinEducation #FutureOfLearning #Inspiration`

### 2. Tweet (Few-Shot)
> AI won't replace teachers, but teachers using AI will replace those who don't. Use it to generate quizzes, simplify complex topics, and get your evenings back. `#EdTech #ArtificialIntelligence`

### 3. Blog Outline
> **Title:** Beyond the Blackboard: How Artificial Intelligence is Revolutionizing Education
>
> 1. Personalized Learning Paths - Tailoring educational content to fit the unique pace, skill level, and learning style of every individual student.
> 2. Automating Administrative Tasks - Reducing the burden of grading, attendance tracking, and scheduling so teachers can focus more on student interaction.
> 3. Intelligent Tutoring Systems - Providing students with 24/7 access to AI-driven virtual tutors that offer instant feedback and customized support.
> 4. Data-Driven Student Insights - Utilizing predictive analytics to identify struggling learners early and implement proactive interventions.
> 5. The Future of Accessible Education - Breaking down language barriers and assisting students with disabilities through advanced speech-to-text and translation tools.

### 4. Few-Shot Comparison & Regeneration
- **Without Few-Shot (Zero-Shot):** Added an emoji and extra blank lines (`"AI isn’t here to replace teachers—it’s here to give them superpowers. 🚀 ..."`).
- **With Few-Shot:** Followed the exact compact two-sentence + two-hashtag structure of the examples (`"AI won’t replace teachers, but teachers using AI will replace those who don't. Use it to automate grading and draft lesson plans so you can focus on human connection. #EdTech #ArtificialIntelligence"`).
- **Regenerated (`"Make it shorter"`):** Tightened the wording to `"AI won’t replace teachers, but teachers who use AI will replace those who don’t. Use it to grade papers and plan lessons so you can focus on your students. #EdTech #ArtificialIntelligence"`.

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
- **Program:** Generative AI Internship — Weeks 1 & 2 (SkillMe)
- **GitHub:** https://github.com/deepaknandha041-bit
