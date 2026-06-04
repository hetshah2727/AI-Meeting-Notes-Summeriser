# MeetMind AI Architecture

## Goal
Build a clean, staged AI product that turns meeting input into structured decisions and follow-up actions.

## Core Flow
1. User pastes a transcript or uploads audio.
2. Audio is transcribed into text.
3. The transcript is cleaned and normalized.
4. The AI layer generates structured outputs.
5. The UI renders the results in readable sections.

## Planned Layers
- Frontend: React
- Backend: FastAPI
- AI Orchestration: LangChain
- Model Provider: Gemini 2.5
- Transcription: Whisper
- Storage: PostgreSQL
- Retrieval: ChromaDB or FAISS

## Supabase Option
If you want managed Postgres without running your own database, Supabase fits directly into this architecture.

Use the Supabase Postgres connection string as `DATABASE_URL`, then apply the SQL in `database/schema.sql` or let the app create tables in development.

Recommended env values:
- `DATABASE_URL=postgresql+psycopg://postgres:<password>@db.<project-ref>.supabase.co:5432/postgres?sslmode=require`
- `AUTO_CREATE_TABLES=true` for local dev, `false` for production once migrations are managed externally

## Design Principles
- Keep outputs structured.
- Keep UI and AI concerns separate.
- Make audio and transcript paths share the same processing pipeline.
- Add persistence and auth only after the core flow is stable.
