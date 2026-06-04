# MeetMind AI

Turn conversations into decisions.

MeetMind AI is a meeting intelligence app that turns a transcript or audio recording into:

- concise summaries
- key decisions
- action items
- deadlines
- follow-up emails
- searchable meeting history

## Roadmap

### Phase 1: Product Definition
- Finalize the MVP scope
- Define the AI output contract
- Lock the UX flow for transcript and audio input

### Phase 2: Project Scaffold
- Create frontend and backend apps
- Add shared prompt and schema assets
- Set up linting, formatting, and testing

### Phase 3: Core AI Pipeline
- Clean transcript input
- Generate summaries
- Extract decisions and action items
- Produce follow-up emails

### Phase 4: Backend API
- Build FastAPI endpoints
- Add validation and response schemas
- Wire AI services into the API

### Phase 5: Frontend Experience
- Build upload and paste-input flow
- Render structured meeting outputs
- Add loading, error, and empty states

### Phase 6: Persistence and Auth
- Add PostgreSQL
- Store meeting history
- Add JWT and Google OAuth

### Phase 7: Audio and RAG
- Add Whisper transcription
- Add vector search over meeting history
- Enable chat with past meetings

### Phase 8: Production Hardening
- Add tests and logging
- Containerize the app
- Prepare cloud deployment

## Initial Stack
- Frontend: React
- Backend: FastAPI
- AI: LangChain + Gemini 2.5
- Transcription: Whisper
- Database: PostgreSQL
- Vector Store: ChromaDB or FAISS

## Project Structure

```text
meetmind-ai/
  frontend/
  backend/
  prompts/
  database/
  tests/
  docs/
```

## Next Step

Build the project scaffold and implement the transcript-to-notes pipeline first.
