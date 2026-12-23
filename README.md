# Vocab AI

An AI-powered vocabulary learning app featuring a **Word of the Day** dashboard, interactive **Practice** sessions, streak tracking, and a **RAG-based AI Tutor** backed by PostgreSQL (`pgvector`), local Ollama embeddings, and the Gemini API.

## Tech Stack

- **Frontend:** Flutter Web
- **Backend:** FastAPI (Python), SQLAlchemy, Pydantic
- **Database:** PostgreSQL + `pgvector` (768-dimensional vector embeddings)
- **AI / RAG Pipeline:**
  - **Embeddings:** Ollama (`nomic-embed-text`, 768-dim)
  - **Chat / Tutor LLM:** Google Gemini (`gemini-3.5-flash-lite`) via LangChain
  - **Auth:** JWT (`ACCESS_TOKEN` / `REFRESH_TOKEN`)
- **Data Ingestion:** Seed script + Scrapy spider (`daily_word`)

## Project Structure

```text
Vocab_AI/
├── backend/
│   ├── app/                # FastAPI routers, RAG chain, config, models
│   ├── scraper/            # Scrapy project (daily_word spider)
│   └── ...                 # Seed scripts & backend dependencies
├── mobile/                 # Flutter app (Web-ready)
├── .env.example            # Environment variable template
└── .gitignore
