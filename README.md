# Vocab AI

**Vocab AI** is a full-stack, AI-powered vocabulary learning platform featuring a daily **Word of the Day** dashboard, interactive **Practice** sessions, streak tracking, and a **RAG-based AI Tutor** powered by PostgreSQL (`pgvector`), local Ollama embeddings, and Google Gemini.

---

## Features

- **Word of the Day Dashboard:** Daily featured vocabulary word with pronunciation, part of speech, concise definitions, synonyms, and **Mark as Learned** tracking.
- **Streak & Goal Tracking:** Tracks daily progress (`0/1 today`), current streak, best streak, and target learning mode (e.g., *Interview & Exam*).
- **Interactive Practice:** Quiz and review workflows backed by your PostgreSQL word bank.
- **RAG-Based AI Tutor (*Ask Tutor*):** Semantic search retrieves the most relevant vocabulary entries from `pgvector` and sends grounded context to Google Gemini for tailored explanations, usage examples, and Q&A.
- **Secure Auth:** JWT authentication with access/refresh tokens and web-safe session handling in Flutter Web.
- **Automated Ingestion Pipeline:** Includes a Scrapy spider (`daily_word`) configured with `ROBOTSTXT_OBEY = True` and `AutoThrottle`, alongside a local seed script for reliable development and demos.

---

## Architecture

```text
Flutter Web (localhost:3000)
        │  REST API + JWT Auth
        ▼
FastAPI Backend (localhost:8000)
   ├── PostgreSQL + pgvector (768-dim embeddings, users, words, streaks)
   ├── Ollama (localhost:11434) ── nomic-embed-text (local embeddings)
   └── Google Gemini API ───────── gemini-3.5-flash-lite (RAG chat responses)
```

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | Flutter Web |
| **Backend** | FastAPI, Python, SQLAlchemy, Pydantic Settings |
| **Database** | PostgreSQL + `pgvector` |
| **Embeddings** | Ollama (`nomic-embed-text`, 768 dimensions) |
| **LLM (RAG Tutor)** | Google Gemini (`gemini-3.5-flash-lite`) via LangChain |
| **Auth & Security** | JWT (`HS256`), rate limiting, strict CORS |
| **Data Ingestion** | Seed script + Scrapy (`daily_word` spider) |

---

## Project Structure

```text
Vocab_AI/
├── backend/
│   ├── app/
│   │   ├── core/           # Settings & configuration loader
│   │   ├── rag/            # RAG chain & vector retrieval logic
│   │   ├── routers/        # Auth, words, practice, and chat endpoints
│   │   └── main.py         # FastAPI entry point
│   └── scraper/
│       ├── vocab_scraper/
│       │   ├── pipelines.py          # Postgres + embedding pipeline
│       │   └── spiders/daily_word.py # Scrapy Word-of-the-Day spider
│       └── scrapy.cfg
├── mobile/
│   └── lib/
│       └── core/
│           └── api_client.dart       # Dio HTTP client & web-safe auth
├── .env.example            # Environment variable template
├── .gitignore
└── README.md
```

---

## Prerequisites

- **Python** 3.11+ recommended *(tested on Python 3.9+)*
- **Flutter SDK** with Web support enabled
- **PostgreSQL** with the `pgvector` extension enabled
- **Ollama** installed and running locally
- **Google Gemini API Key** from [Google AI Studio](https://aistudio.google.com/)

---

## Setup & Local Development

### 1. Clone the Repository

```bash
git clone [https://github.com/Sreejithts090/Vocab-AI.git](https://github.com/Sreejithts090/Vocab-AI.git)
cd Vocab-AI
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` in the **project root** (`Vocab_AI/.env`) and update your values:

```env
# --- Application ---
ENVIRONMENT=development
APP_NAME=Vocab AI API
LOG_LEVEL=INFO
CORS_ORIGINS=http://localhost:3000,[http://127.0.0.1:3000](http://127.0.0.1:3000)

# --- PostgreSQL + pgvector ---
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
POSTGRES_DB=vocab_ai
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_strong_password

# --- JWT & Security ---
JWT_SECRET_KEY=your_generated_secret_key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7

# --- AI Chatbot (RAG) Provider ---
LLM_PROVIDER=gemini
EMBEDDING_PROVIDER=ollama
EMBEDDING_DIM=768
RAG_TOP_K=4

# Local Ollama configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_CHAT_MODEL=llama3.2
OLLAMA_EMBEDDING_MODEL=nomic-embed-text

# Google Gemini configuration
GEMINI_API_KEY=your_gemini_api_key
GEMINI_CHAT_MODEL=gemini-3.5-flash-lite

# --- Daily Scraper ---
SCRAPER_ENABLED=true
SCRAPER_START_URLS=[https://www.merriam-webster.com/word-of-the-day](https://www.merriam-webster.com/word-of-the-day)
```

> **Security:** Never commit `.env` or real API keys. They are excluded via `.gitignore`.

### 3. Pull the Local Embedding Model

```bash
ollama pull nomic-embed-text
```

### 4. Start the Backend (FastAPI)

From `Vocab_AI/backend` (with your virtual environment activated):

```bash
uvicorn app.main:app --reload --port 8000
```

### 5. Start the Frontend (Flutter Web)

From `Vocab_AI/mobile`:

```bash
flutter run -d chrome --web-port 3000
```

Open **`http://localhost:3000`** in Chrome.

---

## Running the Scrapy Ingestion Spider

The scraper lives inside `backend/scraper`. When running it standalone on Windows PowerShell, load the root `.env` into your current shell session first so Pydantic can read settings:

```powershell
cd backend\scraper

Get-Content D:\Vocab_AI\.env | ForEach-Object {
    if ($_ -match '^\s*([^#][^=]+)=(.*)$') {
        [System.Environment]::SetEnvironmentVariable($matches[1].Trim(), $matches[2].Trim(), "Process")
    }
}

scrapy crawl daily_word
```

### Note on Bot Protection
The spider respects `robots.txt` (`ROBOTSTXT_OBEY = True`) and uses `AutoThrottle`. Merriam-Webster's HTML Word-of-the-Day page enforces bot/TLS protection and returns **`403 Forbidden`** to automated HTTP requests. For reliable local development and demos, populate PostgreSQL via the database seed script; for automated production ingestion, switch the source to an official RSS feed or public dictionary API.

---

## Troubleshooting

- **AI Tutor returns `404 Not Found` for Gemini model:** Older models such as `gemini-1.5-flash` and `gemini-2.5-flash` are unavailable for newer API keys. Set `GEMINI_CHAT_MODEL=gemini-3.5-flash-lite` in `.env` and restart Uvicorn.
- **First AI Tutor request times out:** Wait a few seconds for Ollama to finish loading `nomic-embed-text` into memory, then retry—subsequent requests respond much faster.
- **Missing `jwt_secret_key` when running Scrapy:** Run the PowerShell snippet above to load the root `.env` into the process before invoking `scrapy crawl daily_word`.

---

## License

This project is open source and available under the [MIT License](LICENSE).
