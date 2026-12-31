
import json
from pathlib import Path

from app.services.evaluation_runner import (
    evaluate_dataset,
    load_evaluation_dataset,
)
from app.services.retrieval import diagnose_hybrid_search


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    PROJECT_ROOT
    / "apps"
    / "worker"
    / "tests"
    / "fixtures"
    / "retrieval_eval.json"
)

OUTPUT_PATH = (
    PROJECT_ROOT
    / "infrastructure"
    / "evaluation"
    / "retrieval_results.json"
)

ORGANIZATION_ID = "d6305c18-2190-45b2-b4ab-18dccaf8a0c3"
KNOWLEDGE_BASE_ID = "6c87c004-6272-4e65-97b7-3e64adec018a"

TOP_K = 5

def retrieval_fn(
    query: str,
    organization_id: str,
    knowledge_base_id: str | None = None,
    top_k: int = TOP_K,
    rrf_k: int = 60,
) -> dict:
    return diagnose_hybrid_search(
        query=query,
        organization_id=organization_id,
        knowledge_base_id=knowledge_base_id,
        top_k=top_k,
        rrf_k=rrf_k,
        candidate_k=20,
    )

def main() -> None:
    dataset = load_evaluation_dataset(DATASET_PATH)

    results = evaluate_dataset(
        dataset=dataset,
        retrieval_fn=retrieval_fn,
        organization_id=ORGANIZATION_ID,
        knowledge_base_id=KNOWLEDGE_BASE_ID,
        top_k=TOP_K,
    )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    print("\n========== RETRIEVAL EVALUATION ==========")
    print(f"Questions evaluated: {results['total_questions']}")
    print(f"Top K: {results['top_k']}")

    for metric, score in results["metrics"].items():
        print(f"{metric}: {score:.4f}")

    print(f"\nDetailed results saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
