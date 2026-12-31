
import json

import pytest

from app.services.evaluation_runner import (
    evaluate_dataset,
    load_evaluation_dataset,
)


@pytest.fixture
def sample_dataset():
    return [
        {
            "id": "q1",
            "question": "What is RAG?",
            "expected_answer": "RAG retrieves external information.",
            "relevant_chunk_ids": ["A", "B"],
            "category": "definition",
        },
        {
            "id": "q2",
            "question": "What are embeddings?",
            "expected_answer": "Embeddings represent text as vectors.",
            "relevant_chunk_ids": ["C"],
            "category": "concept",
        },
    ]


def test_load_evaluation_dataset(tmp_path, sample_dataset):
    dataset_file = tmp_path / "retrieval_eval.json"
    dataset_file.write_text(json.dumps(sample_dataset), encoding="utf-8")

    result = load_evaluation_dataset(dataset_file)

    assert len(result) == 2
    assert result[0]["id"] == "q1"


def test_loader_rejects_non_array_json(tmp_path):
    dataset_file = tmp_path / "invalid.json"
    dataset_file.write_text('{"id": "q1"}', encoding="utf-8")

    with pytest.raises(ValueError):
        load_evaluation_dataset(dataset_file)


def test_loader_rejects_missing_fields(tmp_path):
    dataset_file = tmp_path / "invalid.json"
    dataset_file.write_text(
        json.dumps([{"id": "q1", "question": "What is RAG?"}]),
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        load_evaluation_dataset(dataset_file)



def test_evaluate_dataset_calculates_average_metrics(sample_dataset):
    def fake_retrieval(**kwargs):
        if kwargs["query"] == "What is RAG?":
            results = [{"id": "A"}, {"id": "X"}]
        else:
            results = [{"id": "C"}, {"id": "Y"}]

        return {
            "vector_results": results,
            "keyword_results": results,
            "fused_results": results,
            "results": results,
        }

    result = evaluate_dataset(
        dataset=sample_dataset,
        retrieval_fn=fake_retrieval,
        organization_id="test-org",
        top_k=2,
    )

    assert result["total_questions"] == 2
    assert result["top_k"] == 2

    assert result["metrics"]["mean_precision_at_k"] == 0.5
    assert result["metrics"]["mean_recall_at_k"] == 0.75
    assert result["metrics"]["mrr"] == 1.0


def test_evaluate_dataset_rejects_empty_dataset():
    with pytest.raises(ValueError):
        evaluate_dataset(
            dataset=[],
            retrieval_fn=lambda **kwargs: [],
            organization_id="test-org",
        )


def test_evaluate_dataset_rejects_invalid_top_k(sample_dataset):
    with pytest.raises(ValueError):
        evaluate_dataset(
            dataset=sample_dataset,
            retrieval_fn=lambda **kwargs: [],
            organization_id="test-org",
            top_k=0,
        )
