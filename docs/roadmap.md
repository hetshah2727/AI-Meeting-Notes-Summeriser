# MeetMind AI Roadmap

## Phase 1 - Product Definition
Goal: finalize the first release scope and the AI output format.

Deliverables:
- MVP feature list
- input and output schema
- prompt strategy
- UX flow for transcript and audio input

## Phase 2 - Scaffold
Goal: create the initial repo structure and tooling.

Deliverables:
- frontend app
- backend app
- prompt templates
- test setup
- environment templates

## Phase 3 - Core AI Pipeline
Goal: turn meeting input into structured notes.

Deliverables:
- transcript cleaner
- summary generator
- decision extractor
- action item extractor
- deadline extractor
- email generator

## Phase 4 - Backend API
Goal: expose the AI pipeline through clean endpoints.

Deliverables:
- FastAPI routes
- schema validation
- error handling
- consistent JSON responses

## Phase 5 - Frontend
Goal: provide a simple product experience.

Deliverables:
- home page
- transcript input
- audio upload
- results view
- loading and error states

## Phase 6 - Persistence and Auth
Goal: support saved meetings and user accounts.

Deliverables:
- PostgreSQL tables
- meeting history
- JWT auth
- Google OAuth

## Phase 7 - Audio and RAG
Goal: support voice workflows and chat over history.

Deliverables:
- Whisper transcription
- vector embeddings
- semantic search
- chat with past meetings

## Phase 8 - Release
Goal: make the app production ready.

Deliverables:
- tests
- logging
- Docker setup
- deployment configuration
