# Semantic retrieval

## Current behavior

- Search is restricted to knowledge items with `review_status = approved`.
- Keyword search is available without an embedding service. It supports category plus explicit industry/technology facets.
- A deployment can register an implementation of `EmbeddingProvider` and select its registry name with `EMBEDDING_PROVIDER`. The provider contract accepts a batch of texts and returns vectors; no provider or API key is configured in this repository.
- Embedding generation rejects unapproved items, chunks approved text, validates vector count/dimensions/finite values, stores provider and model metadata, and is idempotent for unchanged content.
- If approved content or retrieval facets change, the record returns to `pending_review` and existing chunks/embeddings are deleted. Review it again before regenerating embeddings.
- Hybrid search combines lexical and semantic ranks with reciprocal-rank fusion. Its score is a ranking signal, not a probability or quality judgment.

## Storage by database

The migration enables the PostgreSQL `vector` extension and uses pgvector's cosine-distance operator (`<=>`). The vector type is dimension-flexible, and dimensions are recorded per embedding so incompatible models are not compared. Current PostgreSQL retrieval uses exact distance ordering. An approximate index should be added only after choosing a provider/model and measuring the data volume; pgvector's indexing configuration depends on dimensions and query operators. See the [pgvector documentation](https://github.com/pgvector/pgvector) and [pgvector Python/SQLAlchemy examples](https://github.com/pgvector/pgvector-python).

SQLite stores vectors as JSON and computes exact cosine similarity in Python. This supports no-cost local development and tests, but is not intended for a large production corpus.

## Provider and cost boundary

No embedding service is integrated or called by default. `EMBEDDING_PROVIDER` alone is not enough to activate one: deployment code must register a provider adapter first. Before adding a commercial provider, document its current pricing, data handling, limits, and expected cost, then obtain approval. Do not send pending or unrelated data to an embedding service.

## Evaluation

`app/retrieval/evaluation.py` provides offline precision@k, recall@k, and reciprocal-rank metrics. Unit tests exercise filters, approved-only behavior, the pgvector operator SQL generation, deterministic test vectors, idempotent embedding generation, and invalidation after editing an approved record. Test vectors validate the retrieval plumbing only; they do not measure real semantic quality.

## Remaining work

- Select and review a real embedding provider and run cost/data-handling review before enabling it.
- Validate PostgreSQL/Supabase migrations and distance queries against an actual pgvector database.
- Add curated retrieval evaluation cases and record evaluation runs.
- Add source-quality filters and scale-tested approximate indexing after provider dimensions and corpus size are known.
