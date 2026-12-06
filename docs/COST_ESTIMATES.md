# Cost and service planning

No external service has been selected, configured, or called in Stage 1. Costs below are categories and planning assumptions, not current price quotes. Provider prices and free-tier limits change and must be checked immediately before selection.

| Category | Local development | Initial deployment | Low-usage monthly cost | Growth drivers |
|---|---|---|---|---|
| PostgreSQL / Supabase | Local database can avoid hosting charges | Depends on chosen plan | Verify current plan and limits | Compute, storage, backups, bandwidth |
| Hosting | None | Depends on frontend/API host | Verify current free/paid limits | Requests, compute, bandwidth |
| LLM API | Optional; omit for core MVP | Optional | Usage-based if enabled | Tokens, model, request volume |
| Embeddings | Omit until retrieval stage | Optional provider or self-managed | Usage-based if enabled | Corpus size and re-embedding |
| External search/extraction | Manual curation has no API fee | Optional | Verify terms and pricing | Request volume and licensed data |
| Domain | Not needed locally | Optional | Registrar renewal cost | Domain choice/renewal |

**Cost-control plan:** build and validate the foundation locally; do not make paid calls; check official pricing and current free-tier terms before choosing a provider; estimate usage from expected records, request volume, and token sizes; set quotas/alerts where available; require owner approval before activating any paid plan or metered key.

Reliable dollar estimates require selecting vendors, deployment region, and usage assumptions. Those are intentionally undecided in Stage 1.
