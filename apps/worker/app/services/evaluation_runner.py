
import json
from pathlib import Path
from typing import Any, Callable

from app.services.evaluation import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)


def load_evaluation_dataset(
    dataset_path: str | Path,
) -> list[dict[str, Any]]:
    """Load and validate the retrieval evaluation dataset."""
    path = Path(dataset_path)

    with path.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not isinstance(dataset, list):
        raise ValueError("Evaluation dataset must be a JSON array.")

    for item in dataset:
        required_fields = {
            "id",
            "question",
            "expected_answer",
            "relevant_chunk_ids",
            "category",
        }

        if not isinstance(item, dict) or not required_fields.issubset(item):
            raise ValueError("An evaluation item is missing required fields.")

        if not isinstance(item["relevant_chunk_ids"], list):
            raise ValueError("relevant_chunk_ids must be a list.")

    return dataset



def evaluate_dataset(
    dataset: list[dict[str, Any]],
    retrieval_fn: Callable[..., dict[str, Any]],
    organization_id: str,
    knowledge_base_id: str | None = None,
    top_k: int = 5,
    retrieval_kwargs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate retrieval quality and diagnose candidate-stage misses."""

    if not dataset:
        raise ValueError("Evaluation dataset cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    question_results = []

    for item in dataset:
        diagnostic_results = retrieval_fn(
            query=item["question"],
            organization_id=organization_id,
            knowledge_base_id=knowledge_base_id,
            top_k=top_k,
            **(retrieval_kwargs or {}),
        )

        vector_results = diagnostic_results["vector_results"]
        keyword_results = diagnostic_results["keyword_results"]
        fused_results = diagnostic_results["fused_results"]
        retrieved_chunks = diagnostic_results["results"]

        relevant_ids = set(item["relevant_chunk_ids"])

        vector_ids = {chunk["id"] for chunk in vector_results}
        keyword_ids = {chunk["id"] for chunk in keyword_results}
        fused_ids = {chunk["id"] for chunk in fused_results}
        retrieved_ids = [chunk["id"] for chunk in retrieved_chunks]

        retrieved_id_set = set(retrieved_ids)

        question_results.append({
            "question_id": item["id"],
            "category": item["category"],

            "precision_at_k": precision_at_k(
                retrieved_ids, list(relevant_ids), top_k
            ),
            "recall_at_k": recall_at_k(
                retrieved_ids, list(relevant_ids), top_k
            ),
            "reciprocal_rank": reciprocal_rank(
                retrieved_ids, list(relevant_ids)
            ),

            "retrieved_chunk_ids": retrieved_ids,
            "relevant_chunk_ids": list(relevant_ids),

            "diagnostics": {
                "vector_candidate_ids": [
                    chunk["id"] for chunk in vector_results
                ],
                "vector_candidate_details": [
                    {
                        "chunk_id": chunk["id"],
                        "vector_rank": rank,
                        "similarity": chunk.get("similarity"),
                    }
                    for rank, chunk in enumerate(vector_results, start=1)
                ],
                "keyword_candidate_ids": [
                    chunk["id"] for chunk in keyword_results
                ],
                "fused_candidate_ids": [
                    chunk["id"] for chunk in fused_results
                ],
                "fused_candidate_details": [
                    {
                        "chunk_id": chunk["id"],
                        "vector_rank": chunk.get("vector_rank"),
                        "keyword_rank": chunk.get("keyword_rank"),
                        "rrf_score": chunk.get("rrf_score"),
                    }
                    for chunk in fused_results
                ],
                "relevant_in_vector": sorted(
                    relevant_ids & vector_ids
                ),
                "relevant_in_keyword": sorted(
                    relevant_ids & keyword_ids
                ),
                "relevant_in_candidates": sorted(
                    relevant_ids & fused_ids
                ),
                "relevant_in_final_top_k": sorted(
                    relevant_ids & retrieved_id_set
                ),

                "missing_from_vector": sorted(
                    relevant_ids - vector_ids
                ),
                "missing_from_keyword": sorted(
                    relevant_ids - keyword_ids
                ),
                "missing_from_candidates": sorted(
                    relevant_ids - fused_ids
                ),
                "missing_from_final_top_k": sorted(
                    relevant_ids - retrieved_id_set
                ),
            },
        })

    count = len(question_results)

    return {
        "total_questions": count,
        "top_k": top_k,
        "metrics": {
            "mean_precision_at_k": sum(
                item["precision_at_k"] for item in question_results
            ) / count,
            "mean_recall_at_k": sum(
                item["recall_at_k"] for item in question_results
            ) / count,
            "mrr": sum(
                item["reciprocal_rank"] for item in question_results
            ) / count,
        },
        "results": question_results,
    }
