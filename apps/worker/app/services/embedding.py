
from functools import lru_cache
from typing import Sequence

import numpy as np
import torch
from sentence_transformers import SentenceTransformer


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIMENSION = 384
DEFAULT_BATCH_SIZE = 4
MAX_SEQUENCE_LENGTH = 256


def get_device() -> str:
    """Select CUDA when available, otherwise use CPU."""
    return "cuda" if torch.cuda.is_available() else "cpu"


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    """Load and cache one embedding model instance."""
    model = SentenceTransformer(
        MODEL_NAME,
        device=get_device(),
    )

    model.max_seq_length = MAX_SEQUENCE_LENGTH

    dimension = model.get_sentence_embedding_dimension()

    if dimension != EMBEDDING_DIMENSION:
        raise RuntimeError(
            f"Expected {EMBEDDING_DIMENSION} dimensions, "
            f"received {dimension}."
        )

    return model


def encode_texts(
    texts: Sequence[str],
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> list[list[float]]:
    """Generate normalized embeddings for multiple texts."""

    if batch_size <= 0:
        raise ValueError("batch_size must be greater than zero.")

    if not texts:
        return []

    if any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError("All input texts must be non-empty strings.")

    model = get_embedding_model()

    embeddings = model.encode(
        list(texts),
        batch_size=batch_size,
        show_progress_bar=False,
        convert_to_numpy=True,
        normalize_embeddings=True,
    )

    embeddings = np.asarray(embeddings, dtype=np.float32)

    if embeddings.shape != (len(texts), EMBEDDING_DIMENSION):
        raise RuntimeError(
            f"Unexpected embedding shape: {embeddings.shape}"
        )

    if not np.isfinite(embeddings).all():
        raise RuntimeError("Embedding output contains invalid values.")

    return embeddings.tolist()


def encode_query(query: str) -> list[float]:
    """Generate a normalized embedding for one query."""
    return encode_texts([query])[0]
