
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
RRF_VALUES = [10, 30, 60]
CANDIDATE_K = 20

RETRIEVAL_CONFIG = {
    "rrf_k": 60,
    "candidate_k": CANDIDATE_K,
}

def retrieval_fn(
    query: str,
    organization_id: str,
    knowledge_base_id: str | None = None,
    top_k: int = TOP_K,
) -> dict:
    return diagnose_hybrid_search(
        query=query,
        organization_id=organization_id,
        knowledge_base_id=knowledge_base_id,
        top_k=top_k,
        **RETRIEVAL_CONFIG,
    )
    
def main() -> None:
    dataset = load_evaluation_dataset(DATASET_PATH)

    for rrf_value in RRF_VALUES:
        retrieval_config = {
            "rrf_k": rrf_value,
            "candidate_k": CANDIDATE_K,
        }

        results = evaluate_dataset(
            dataset=dataset,
            retrieval_fn=diagnose_hybrid_search,
            organization_id=ORGANIZATION_ID,
            knowledge_base_id=KNOWLEDGE_BASE_ID,
            top_k=TOP_K,
            retrieval_kwargs=retrieval_config,
        )

        output_path = (
            OUTPUT_PATH.parent / f"retrieval_results_rrf_{rrf_value}.json"
        )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(results, indent=2),
            encoding="utf-8",
        )

        print(f"\n========== RRF K = {rrf_value} ==========")
        print(f"Questions evaluated: {results['total_questions']}")

        for metric, score in results["metrics"].items():
            print(f"{metric}: {score:.4f}")

        print(f"Results saved to: {output_path}")

if __name__ == "__main__":
    main()
