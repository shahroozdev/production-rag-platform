
import numpy as np
import pytest

from app.services.embedding import (
    EMBEDDING_DIMENSION,
    encode_query,
    encode_texts,
    get_device,
)


def test_get_device_returns_valid_device() -> None:
    assert get_device() in {"cuda", "cpu"}


def test_encode_texts_rejects_empty_string() -> None:
    with pytest.raises(ValueError):
        encode_texts([""])


def test_encode_texts_rejects_whitespace() -> None:
    with pytest.raises(ValueError):
        encode_texts(["   "])


def test_encode_texts_rejects_invalid_batch_size() -> None:
    with pytest.raises(ValueError):
        encode_texts(["Hello"], batch_size=0)


def test_encode_texts_returns_empty_list_without_loading_model() -> None:
    assert encode_texts([]) == []


def test_encode_texts_returns_normalized_embeddings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeModel:
        def encode(
            self,
            texts: list[str],
            **kwargs: object,
        ) -> np.ndarray:
            assert kwargs["normalize_embeddings"] is True

            return np.ones(
                (len(texts), EMBEDDING_DIMENSION),
                dtype=np.float32,
            ) / np.sqrt(EMBEDDING_DIMENSION)

    monkeypatch.setattr(
        "app.services.embedding.get_embedding_model",
        lambda: FakeModel(),
    )

    embeddings = encode_texts(["Hello world", "RAG platform"])

    assert len(embeddings) == 2
    assert len(embeddings[0]) == EMBEDDING_DIMENSION
    assert np.isclose(np.linalg.norm(embeddings[0]), 1.0)


def test_encode_query_returns_single_embedding(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_embedding = [0.1] * EMBEDDING_DIMENSION

    monkeypatch.setattr(
        "app.services.embedding.encode_texts",
        lambda texts: [fake_embedding],
    )

    result = encode_query("What is RAG?")

    assert result == fake_embedding
    assert len(result) == EMBEDDING_DIMENSION
