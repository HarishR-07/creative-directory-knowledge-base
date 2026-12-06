# API plan

The API is not implemented in Stage 1. The future FastAPI service should expose versioned, documented endpoints for:

- Health and readiness.
- Knowledge list/detail/create/update/archive, with category, industry, technology, and review filters.
- Source list/detail/register and source-version history.
- Review queue and approve/reject actions.
- CSV/JSON import job creation and job status.
- Authenticated bounded CSV/JSON knowledge imports (up to 500 records; CSV body capped at 2 MB) with duplicate/source validation and row-level issues.
- Approved knowledge CSV export.
- Search with keyword/vector options and filters.
- Technology catalogue and comparisons.
- Deterministic color contrast calculation for opaque `#RRGGBB` foreground/background pairs.

Administrative writes must require authentication and authorization. Validate all request bodies with Pydantic and return stable error formats. Never expose secrets, raw internal exception details, or unreviewed knowledge through the future consumer retrieval API by default. Add OpenAPI documentation through FastAPI and keep this file aligned when endpoints are implemented.

Current implemented import routes accept JSON objects or UTF-8 CSV text, not multipart file uploads. Imported records remain pending review unless an allowed draft status is explicitly supplied. Export includes approved records only. Routes require the configured admin bearer token.

`POST /api/v1/colors/contrast` computes the WCAG contrast ratio in code. It returns a numeric ratio only; callers must select the applicable WCAG criterion and text-size context rather than treating the ratio alone as an accessibility verdict.
