# Internal knowledge dashboard

This is the Next.js administration interface for the existing FastAPI knowledge base. It reads and writes the same database through authenticated backend endpoints; it does not ship sample catalogue data.

## Local development

1. Install Node.js 20.9 or later.
2. From `backend/`, activate the repository's `.venv`, copy the repository root `.env.example` to `.env` and set an admin username, an Argon2 password hash, and a unique secret of at least 32 bytes. Apply migrations with `python -m alembic upgrade head` and start FastAPI on port 8000.
3. From `frontend/`, install npm dependencies and copy `.env.example` to `.env.local` if the backend is not at `http://127.0.0.1:8000`.
4. Run `npm run dev` and open `http://localhost:3000`.

The frontend server proxies requests to the fixed `BACKEND_API_URL` origin. It stores the short-lived bearer token in an HTTP-only, same-site cookie; client JavaScript cannot read the token. HTTPS must be used in production so the cookie is secure. Keep the frontend and backend behind trusted origins and apply proxy-level rate limits before public deployment.

## Scope and current limits

- The UI supports overview, knowledge browse/detail/edit/create, review decisions, source registration, initial catalogue browsing, JSON/CSV import, approved CSV export, ingestion-job viewing, and retrieval testing.
- Catalogue sections are read-only where corresponding write APIs and structured models do not yet exist. Empty sections reflect the database, not mock data.
- The current API is single-admin. Role-specific permissions, a login rate limiter, URL ingestion, and multi-user isolation are not implemented yet.
- No AI/embedding provider or paid service is configured.
