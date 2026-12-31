
import pytest

from app.services.evaluation import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)


RELEVANT_IDS = ["A", "B"]
RETRIEVED_IDS = ["X", "A", "Y", "B", "Z"]


def test_precision_at_k():
    result = precision_at_k(RETRIEVED_IDS, RELEVANT_IDS, k=3)

    assert result == pytest.approx(1 / 3)


def test_recall_at_k():
    result = recall_at_k(RETRIEVED_IDS, RELEVANT_IDS, k=3)

    assert result == pytest.approx(1 / 2)


def test_reciprocal_rank():
    result = reciprocal_rank(RETRIEVED_IDS, RELEVANT_IDS)

    assert result == pytest.approx(1 / 2)


def test_reciprocal_rank_returns_one_for_first_result():
    result = reciprocal_rank(["A", "X", "B"], RELEVANT_IDS)

    assert result == 1.0


def test_reciprocal_rank_returns_zero_when_no_relevant_result():
    result = reciprocal_rank(["X", "Y", "Z"], RELEVANT_IDS)

    assert result == 0.0


def test_precision_returns_zero_for_empty_relevant_ids():
    result = precision_at_k(["A", "B"], [], k=2)

    assert result == 0.0


def test_recall_returns_zero_for_empty_relevant_ids():
    result = recall_at_k(["A", "B"], [], k=2)

    assert result == 0.0


@pytest.mark.parametrize("k", [0, -1])
def test_precision_rejects_invalid_k(k):
    with pytest.raises(ValueError):
        precision_at_k(RETRIEVED_IDS, RELEVANT_IDS, k)


@pytest.mark.parametrize("k", [0, -1])
def test_recall_rejects_invalid_k(k):
    with pytest.raises(ValueError):
        recall_at_k(RETRIEVED_IDS, RELEVANT_IDS, k)
        
def test_precision_uses_k_when_fewer_results_are_returned():
    result = precision_at_k(["A", "X"], ["A"], k=5)

    assert result == pytest.approx(1 / 5)