"""Small offline retrieval metrics used by the checked-in evaluation fixtures."""


def evaluate_ranking(retrieved_ids: list[str], relevant_ids: set[str], k: int = 10) -> dict[str, float]:
    if k < 1:
        raise ValueError("k must be at least 1")
    ranked = retrieved_ids[:k]
    hits = [index for index, item_id in enumerate(ranked, start=1) if item_id in relevant_ids]
    return {
        f"precision_at_{k}": len(hits) / k,
        f"recall_at_{k}": len(hits) / len(relevant_ids) if relevant_ids else 0.0,
        "reciprocal_rank": 1 / hits[0] if hits else 0.0,
    }
