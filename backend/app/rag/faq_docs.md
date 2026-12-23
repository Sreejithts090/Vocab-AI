# Vocab AI — Frequently Asked Questions & Learning Guide

## What is Vocab AI?
Vocab AI is a mobile vocabulary trainer built for candidates preparing for job interviews (behavioral, product, and technical) and competitive exams such as GRE, IELTS, TOEFL, CAT, and UPSC. Every day, the platform introduces a high-impact vocabulary word along with pronunciation, definition, synonyms, antonyms, and contextual examples across three scenarios: **Interview**, **Competitive Exam**, and **Daily Life**.

## How does the daily word work?
A scheduled backend pipeline uses a polite Scrapy spider (`ROBOTSTXT_OBEY = True` and `AUTOTHROTTLE_ENABLED = True`) triggered daily by APScheduler to collect a new Word of the Day and deduplicate it inside PostgreSQL. On the Home screen, you always see the featured word for today (or the latest curated word if you run locally without scraping).

## How do daily learning goals and streaks work?
You can set a daily target between **1 and 20 words per day**, pick your primary exam track, and configure your preferred reminder time. Completing a word increments your progress ring for the day. Your **current streak** increases by 1 when you complete at least one word on consecutive calendar days in your configured timezone. Missing a full calendar day resets the current streak back to 1 on your next completion, while your **longest streak** is always preserved.

## How do notifications and reminders work?
Vocab AI supports both **local scheduled notifications** on your device (via `flutter_local_notifications`) and **Firebase Cloud Messaging (FCM)** push notification hooks. When you grant notification permission and update your reminder time in Goal Settings, the app reschedules your daily reminder automatically and syncs your FCM token with the backend via `PUT /auth/fcm-token`.

## How should I practice each word using the three context tabs?
1. **Interview Tab:** Focus on crisp, executive, and STAR-method phrasing. Practice saying one sentence aloud describing a project decision or trade-off using the word.
2. **Competitive Exam Tab:** Notice tone, register, synonyms, and antonyms. Exam questions frequently test subtle contrast words or sentence equivalence.
3. **Daily Life Tab:** Anchor the word in a casual message, journal note, or conversation so it moves from passive recognition into active memory.

## What can the AI Tutor chatbot help with?
The RAG-powered AI Tutor retrieves grounded facts from this FAQ knowledge base and all vocabulary words indexed inside PostgreSQL (`pgvector`). You can ask:
- How a word differs from close synonyms (for example, *pragmatic* vs *practical* or *laconic* vs *terse*).
- How to rewrite an interview answer using today's word.
- Exam tips, pronunciation breakdowns, or example sentences tailored to GRE, IELTS, CAT, UPSC, or software engineering interviews.
- Questions about Vocab AI features, goals, streaks, notifications, or account security.

## How does the AI Tutor avoid hallucinations?
The backend embeds your question, retrieves the most semantically relevant FAQ and vocabulary chunks using cosine similarity in `pgvector`, and constrains the LLM to answer strictly from that retrieved context. Every response lists its source citations so you can verify where each fact came from.

## How is my account kept secure?
- Passwords are hashed using **Argon2** and are never stored in plain text.
- Access tokens expire after **15 minutes** and are signed with JWT.
- Refresh tokens last **7 days**, rotate on every use, and are stored only as **SHA-256 hashes** in PostgreSQL. If a previously rotated refresh token is replayed, Vocab AI automatically revokes the entire token family and asks you to sign in again.
- On mobile, tokens are stored exclusively inside encrypted device storage (`flutter_secure_storage` using Android EncryptedSharedPreferences and iOS Keychain).
- All database access uses parameterized SQLAlchemy ORM queries with strict Pydantic v2 validation and rate limiting.

## Can I switch between local Ollama, Gemini, and OpenAI?
Yes. Administrators configure `LLM_PROVIDER` and `EMBEDDING_PROVIDER` in `.env` (`ollama`, `gemini`, or `openai`) along with the matching `EMBEDDING_DIM`. Whenever `EMBEDDING_DIM` or the embedding provider changes, re-run `python -m app.rag.ingest --reset` so stored `pgvector` embeddings stay consistent.

## Troubleshooting: Why did the AI Tutor say it is unavailable?
If the backend is running locally without a running Ollama daemon or valid `GEMINI_API_KEY` / `OPENAI_API_KEY`, the `/chat` endpoint returns a clear 503 message instead of failing silently. Start Ollama and pull `llama3.2` + `nomic-embed-text`, or configure a cloud API key in `.env`, then run `python -m app.rag.ingest`.
