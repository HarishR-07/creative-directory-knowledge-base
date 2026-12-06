# Ingestion pipeline plan

## Workflow

```text
Source registration / manual entry
→ permitted content extraction
→ cleaning and normalization
→ schema validation
→ optional AI-assisted classification and structured draft
→ duplicate/conflict checks
→ human review
→ approved database record with provenance
→ embedding generation for approved relevant content
→ filtered search and retrieval
```

## MVP behavior

- Manual entry, CSV, and JSON imports validate into a common draft schema.
- Import reports include accepted, rejected, duplicate, and pending-review counts with row-level errors.
- Idempotency keys and normalized hashes prevent accidental repeated ingestion.
- Source metadata and content version are preserved; changed source content triggers reviewable reprocessing.
- AI providers are optional and hidden behind an interface. Structured output is validated and stays pending review.
- Approval, rejection, edit, and archive actions create review history and audit events.
- Only approved knowledge is eligible for embedding by default.

## Safe URL ingestion requirements

When implemented, allow only HTTP/HTTPS; reject credentials in URLs and unsafe schemes; resolve and block loopback, private, link-local, and reserved IPs; revalidate redirect targets; apply connection/read timeouts and response byte limits; restrict content types; do not execute scripts; and treat returned text as untrusted data. Respect robots rules, terms, and API limits. Prefer registered trusted documentation sources and manual curation.

## Failure handling

Jobs should record state, timestamps, source, retries, and sanitized errors. Partial imports must be explicit and recoverable; never silently discard source provenance. Reprocessing creates a new version/draft and does not overwrite approved content without review.
