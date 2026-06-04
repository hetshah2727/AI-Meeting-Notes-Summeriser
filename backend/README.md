# Backend

FastAPI service for MeetMind AI.

Planned responsibilities:
- receive transcript input
- receive audio uploads
- call the AI pipeline
- validate structured outputs
- return meeting summary artifacts

## Database

This backend is Supabase-ready because Supabase exposes PostgreSQL.

Set `DATABASE_URL` to the Supabase Postgres URL, then either:
- run `database/schema.sql` in the Supabase SQL editor, or
- keep `AUTO_CREATE_TABLES=true` for local development

If `DATABASE_URL` is not set, the app still runs without persistence.
