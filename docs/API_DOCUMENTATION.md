# API plan

The API is not implemented in Stage 1. The future FastAPI service should expose versioned, documented endpoints for:

- Health and readiness.
- Knowledge list/detail/create/update/archive, with category, industry, technology, and review filters.
- Source list/detail/register and source-version history.
- Review queue and approve/reject actions.
- CSV/JSON import job creation and job status.
- Approved knowledge export.
- Search with keyword/vector options and filters.
- Technology catalogue and comparisons.

Administrative writes must require authentication and authorization. Validate all request bodies with Pydantic and return stable error formats. Never expose secrets, raw internal exception details, or unreviewed knowledge through the future consumer retrieval API by default. Add OpenAPI documentation through FastAPI and keep this file aligned when endpoints are implemented.
