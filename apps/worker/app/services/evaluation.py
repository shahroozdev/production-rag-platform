
from collections.abc import Sequence


def precision_at_k(
    retrieved_ids: Sequence[str],
    relevant_ids: Sequence[str],
    k: int,
) -> float:
    """Calculate the proportion of top-k retrieved chunks that are relevant."""
    if k <= 0:
        raise ValueError("k must be greater than zero.")

    if not relevant_ids:
        return 0.0

    top_k = retrieved_ids[:k]

    if not top_k:
        return 0.0

    relevant_set = set(relevant_ids)
    relevant_retrieved = sum(
        1 for chunk_id in top_k if chunk_id in relevant_set
    )

    return relevant_retrieved / k


def recall_at_k(
    retrieved_ids: Sequence[str],
    relevant_ids: Sequence[str],
    k: int,
) -> float:
    """Calculate the proportion of relevant chunks found in the top-k results."""
    if k <= 0:
        raise ValueError("k must be greater than zero.")

    relevant_set = set(relevant_ids)

    if not relevant_set:
        return 0.0

    top_k = set(retrieved_ids[:k])

    return len(top_k.intersection(relevant_set)) / len(relevant_set)


def reciprocal_rank(
    retrieved_ids: Sequence[str],
    relevant_ids: Sequence[str],
) -> float:
    """Calculate the reciprocal rank of the first relevant result."""
    relevant_set = set(relevant_ids)

    if not relevant_set:
        return 0.0

    for rank, chunk_id in enumerate(retrieved_ids, start=1):
        if chunk_id in relevant_set:
            return 1.0 / rank

    return 0.0
