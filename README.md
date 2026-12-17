# ContentForge: Prompt-Powered Content Generator

An interactive Python CLI application built during **Week 1 of the SkillMe Generative AI Internship** that uses the **Google Gemini API** (`google-genai` SDK) to generate unique, ready-to-post social media captions from any user-provided topic.

---

## Project Overview

ContentForge accepts a topic and preferred tone from the user in the terminal, builds a structured prompt using prompt engineering principles, sends a live request to Google's Gemini model (`gemini-2.5-flash`), and returns **3 distinct, non-repetitive social media captions**.

The codebase is organized into modular layers (`config.py`, `generator.py`, and `main.py`) so additional LLM providers such as **Groq** can be integrated later without rewriting the CLI or prompt logic.

---

## Features

- **3 Unique Captions per Topic**: Generates three distinct angles (hook, insight, call-to-action) for every topic.
- **Selectable Tones**: Supports **Casual**, **Professional**, and **Funny** tones.
- **Optional Customization**: Choose target platform (`General`, `Instagram`, `LinkedIn`, `Facebook`), caption length (`Short`, `Medium`, `Long`), and whether to include hashtags.
- **Interactive Terminal Loop**: Continuously accepts multiple topics until the user enters `quit` (or `exit`).
- **Modular LLM Architecture**: Built around a clean provider registry (`_PROVIDER_HANDLERS`) in `generator.py` for future Groq integration.
- **Secure Credential Handling**: Loads `GEMINI_API_KEY` from `.env` using `python-dotenv`, excludes `.env` via `.gitignore`, and never prints keys in error messages.
- **Graceful Error Handling**: Handles empty inputs, missing/placeholder keys, invalid API keys, quota limits, server errors, and network failures without crashing.

---

## Technologies Used

- **Python 3.10+**
- **Google Gemini API** (`gemini-2.5-flash` free tier)
- **Official Google GenAI Python SDK** (`google-genai`)
- **python-dotenv** (`.env` environment variable loading)
- **Git & GitHub**
- **VS Code**

---

## Project Structure

```text
ContentForge/
│
├── main.py                # Interactive CLI application loop and user prompts
├── generator.py           # Prompt engineering, Gemini API integration, and error handling
├── config.py              # Environment loading (.env), key validation, and model settings
├── requirements.txt       # Python package dependencies
├── .env                   # Local secret API key (ignored by Git)
├── .env.example           # Safe template showing required environment variables
├── .gitignore             # Rules excluding .env, venv/, and cache files from Git
├── README.md              # Project documentation
│
└── screenshots/
    └── demo_screenshot.png
```

---

## Installation Instructions

1. **Clone the repository** (or open the `ContentForge` project folder):

   ```bash
   git clone https://github.com/deepaknandha041-bit/ContentForge-GenAI-Internship.git
   cd ContentForge-GenAI-Internship
   ```

2. **Create a virtual environment**:

   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment**:

   - **Windows (PowerShell / Command Prompt):**
     ```cmd
     venv\Scripts\activate
     ```
     *(If PowerShell blocks script execution, run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once, or use `venv\Scripts\python.exe` directly.)*

   - **Linux / macOS:**
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies**:

   ```bash
   pip install -r requirements.txt
   ```

---

## API Key Setup (Google AI Studio)

1. Visit [Google AI Studio](https://aistudio.google.com/apikey) and sign in with your Google account.
2. Click **Create API key** and copy your free-tier Gemini API key.
3. In the `ContentForge/` folder, copy `.env.example` to `.env` (if `.env` does not already exist):

   - **Windows:** `copy .env.example .env`
   - **Linux / macOS:** `cp .env.example .env`

4. Open `.env` and replace the placeholder with your real key:

   ```env
   GEMINI_API_KEY=your_actual_gemini_api_key
   ```

> **Note:** Never wrap the key in extra quotes unless needed, and never share or commit `.env`.

---

## How to Run the Application

With your virtual environment activated and `.env` configured, run:

```bash
python main.py
```

Follow the on-screen prompts to enter a topic, select a tone (`Casual`, `Professional`, or `Funny`), and optionally customize platform, length, and hashtags. Type `quit` to exit.

---

## Example Terminal Layout

> Below is the expected CLI interaction format (actual captions are generated live from the Gemini API when you run `python main.py`):

```text
========================================
Welcome to ContentForge!
Prompt-Powered Social Media Caption Generator
========================================
Type 'quit' at any time to exit.

Enter a topic: Artificial Intelligence
Select tone [1] Casual (default), [2] Professional, [3] Funny: 1
Customize platform, length & hashtags? (y/N): n

Generating captions...

Caption 1:
<Live Gemini-generated caption 1 with hashtags>

Caption 2:
<Live Gemini-generated caption 2 with hashtags>

Caption 3:
<Live Gemini-generated caption 3 with hashtags>

Enter another topic or type 'quit' to exit: quit
Thank you for using ContentForge. Goodbye!
```

---

## Security Considerations

- **Never hardcode API keys** inside Python source files (`main.py`, `generator.py`, `config.py`).
- **Keep `.env` out of version control**: `.gitignore` explicitly blocks `.env`, `.env.local`, and `venv/`.
- **Provide `.env.example` safely**: Contains only placeholder text (`your_gemini_api_key_here`).
- **Verify `.env` is ignored before committing**:

  ```bash
  git status
  git check-ignore .env
  git ls-files
  ```

  - `git status` must **not** list `.env` under untracked or staged files.
  - `git check-ignore .env` should print `.env`.
  - `git ls-files` must **not** show `.env`.

---

## Future Improvements

- Add **Groq** (`GROQ_API_KEY`) as a second provider inside `generator.py`'s `_PROVIDER_HANDLERS` registry.
- Add ability to export generated captions to Markdown, TXT, or CSV files.
- Build a web frontend using Streamlit or FastAPI.
- Add unit tests with mocked provider responses alongside live integration checks.

---

## Author

- **Name:** Deepak A
- **Program:** Generative AI Internship — Week 1 (SkillMe)
- **GitHub:** https://github.com/deepaknandha041-bit
